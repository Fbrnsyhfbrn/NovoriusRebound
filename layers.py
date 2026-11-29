"""Novorius *application-specific* editable bitmap-layer payload in JPEG XL.

The displayed JPEG XL image remains a standards-compatible flattened preview.
Separate source RGBA PNG images are stored losslessly in a private `nvrL` box.
This is NOT a native JPEG XL layer API, a CDR object, or vector reconstruction.
Other JPEG XL readers can safely ignore the application box.
"""
import hashlib
import io
import json
import os
import re
import shutil
import struct
import tempfile
import zipfile
from pathlib import Path

from PIL import Image, ImageSequence

JXL_SIGNATURE = b'\x00\x00\x00\x0cJXL \x0d\x0a\x87\x0a'
JXL_FTYP = struct.pack('>I4s4sI4s', 20, b'ftyp', b'jxl ', 0, b'jxl ')
CUSTOM_TYPE = b'nvrL'
PAYLOAD_MARKER = b'NVL1'
MAX_BOX_BYTES = 512 * 1024 * 1024
MAX_LAYERS = 200
MAX_PIXELS = 120_000_000


def _box(kind, payload):
    if len(kind) != 4:
        raise ValueError('Invalid JPEG XL box identifier')
    size = len(payload) + 8
    if size < 2**32:
        return struct.pack('>I4s', size, kind) + payload
    return struct.pack('>I4sQ', 1, kind, len(payload) + 16) + payload


def _boxes(stream):
    """Read box headers without loading potentially large codestreams into RAM."""
    stream.seek(0, os.SEEK_END)
    end = stream.tell()
    stream.seek(0)
    if stream.read(12) != JXL_SIGNATURE:
        raise ValueError('Not a JPEG XL container (no custom layers)')
    offset = 12
    while offset < end:
        stream.seek(offset)
        raw = stream.read(8)
        if len(raw) != 8:
            raise ValueError('Truncated JPEG XL box header')
        size, kind = struct.unpack('>I4s', raw)
        header = 8
        if size == 1:
            bigger = stream.read(8)
            if len(bigger) != 8:
                raise ValueError('Truncated JPEG XL extended box header')
            size = struct.unpack('>Q', bigger)[0]
            header = 16
        elif size == 0:
            size = end - offset
        if size < header or offset + size > end:
            raise ValueError('Invalid/truncated JPEG XL box length')
        yield kind, offset + header, size - header
        offset += size


def _containerize(src, dest):
    """Promote naked JPEG XL codestream to the standard box container."""
    with open(src, 'rb') as inp, open(dest, 'wb') as out:
        head = inp.read(12)
        inp.seek(0)
        if head == JXL_SIGNATURE:
            shutil.copyfileobj(inp, out)
        elif head.startswith(b'\xff\x0a'):
            size = os.path.getsize(src)
            out.write(JXL_SIGNATURE)
            out.write(JXL_FTYP)
            if size + 8 < 2**32:
                out.write(struct.pack('>I4s', size + 8, b'jxlc'))
            else:
                out.write(struct.pack('>I4sQ', 1, b'jxlc', size + 16))
            shutil.copyfileobj(inp, out)
        else:
            raise ValueError('Encoder produced an invalid JPEG XL signature')


def add_layer_payload(src, dest, images, names, report=lambda msg: None):
    """Create readable JXL preview + private lossless PNG layers in one file."""
    if not images or len(images) != len(names) or len(images) > MAX_LAYERS:
        raise ValueError('Invalid layer count')
    if sum(im.width * im.height for im in images) > MAX_PIXELS:
        raise ValueError('Layer pixel budget exceeded')
    canvas = (max(im.width for im in images), max(im.height for im in images))
    with tempfile.TemporaryDirectory(prefix='novorius-layerbox-') as tmp:
        archive = Path(tmp) / 'layers.zip'
        manifest = {'application':'JXL Novorius', 'schema':1, 'canvas':list(canvas),
                    'coordinates':'top-left', 'layers':[]}
        with zipfile.ZipFile(archive, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=6) as z:
            for number, (im, name) in enumerate(zip(images, names), start=1):
                png = io.BytesIO()
                im.convert('RGBA').save(png, format='PNG', optimize=True, **{k:im.info[k] for k in ('dpi','icc_profile') if im.info.get(k)})
                data = png.getvalue()
                entry = 'layers/%04d.png' % number
                z.writestr(entry, data)
                manifest['layers'].append({'order':number, 'name':str(name)[:160],
                    'file':entry, 'x':0, 'y':0, 'width':im.width, 'height':im.height,
                    'sha256':hashlib.sha256(data).hexdigest()})
            z.writestr('manifest.json', json.dumps(manifest,ensure_ascii=False,separators=(',',':')).encode('utf-8'))
        if archive.stat().st_size > MAX_BOX_BYTES:
            raise ValueError('Embedded layers exceed 512 MiB safety limit')
        # Place metadata BEFORE the jxlc codestream. Some readers reject or
        # repeatedly retry a custom box found after the codestream.
        container = Path(tmp)/'preview-container.jxl'
        _containerize(src, container)
        with open(container,'rb') as inp:
            boxes = _boxes(inp)
            kind, pos, length = next(boxes)
            if kind != b'ftyp':
                raise ValueError('JPEG XL container lacks the mandatory File Type box')
            insert_at = pos + length
            with open(dest, 'wb') as outf, open(archive,'rb') as archivef:
                inp.seek(0)
                outf.write(inp.read(insert_at))
                data = PAYLOAD_MARKER + archivef.read()
                outf.write(_box(CUSTOM_TYPE, data))
                shutil.copyfileobj(inp, outf)
        report('Lossless source bitmap layers embedded before codestream: %d layers' % len(images))
    return manifest


def _read_payload(jxl):
    """Return custom ZIP only when intentionally written by Novorius."""
    with open(jxl,'rb') as stream:
        for kind, start, size in _boxes(stream):
            if kind != CUSTOM_TYPE:
                continue
            if size < 8 or size > MAX_BOX_BYTES + len(PAYLOAD_MARKER):
                raise ValueError('Invalid/oversize Novorius layer payload')
            stream.seek(start)
            if stream.read(4) != PAYLOAD_MARKER:
                raise ValueError('Unknown Novorius layer payload version')
            return io.BytesIO(stream.read(size - 4))
    return None


def _sanitize(name):
    return re.sub(r'[^A-Za-z0-9._-]+','_',str(name))[:70].strip('._') or 'image'


def _unpack_embedded(jxl, target, report):
    payload = _read_payload(jxl)
    if payload is None:
        return None
    with zipfile.ZipFile(payload,'r') as archive:
        names = archive.namelist()
        if 'manifest.json' not in names or len(names) > MAX_LAYERS + 1:
            raise ValueError('Invalid embedded layer manifest')
        info = archive.getinfo('manifest.json')
        if info.file_size > 256_000:
            raise ValueError('Embedded layer manifest too large')
        manifest = json.loads(archive.read('manifest.json'))
        layers = manifest.get('layers')
        canvas = manifest.get('canvas')
        if manifest.get('schema') != 1 or not isinstance(layers,list) or not 1 <= len(layers) <= MAX_LAYERS:
            raise ValueError('Unsupported layer schema')
        if (not isinstance(canvas,list) or len(canvas) != 2 or
                any(type(x) is not int or x <= 0 for x in canvas) or canvas[0]*canvas[1] > MAX_PIXELS):
            raise ValueError('Invalid embedded canvas')
        if len(names) != len(layers) + 1:
            raise ValueError('Unexpected embedded archive entries')
        pixels = 0
        results = []
        for i, layer in enumerate(layers, 1):
            member = 'layers/%04d.png' % i
            if layer.get('file') != member or layer.get('order') != i or member not in names:
                raise ValueError('Invalid embedded layer archive layout')
            w,h=layer.get('width'),layer.get('height')
            x,y=layer.get('x'),layer.get('y')
            if (any(type(v) is not int for v in (w,h,x,y)) or w<1 or h<1 or
                    x<0 or y<0 or x+w>canvas[0] or y+h>canvas[1]):
                raise ValueError('Invalid layer dimensions or position')
            pixels += w*h
            if pixels > MAX_PIXELS:
                raise ValueError('Embedded layer pixel budget exceeded')
            entry=archive.getinfo(member)
            if entry.file_size > 4*w*h + 2_000_000:
                raise ValueError('Layer PNG file suspiciously large')
            data=archive.read(member)
            if hashlib.sha256(data).hexdigest() != layer.get('sha256'):
                raise ValueError('Embedded layer checksum mismatch')
            with Image.open(io.BytesIO(data)) as im:
                if im.format != 'PNG' or im.size != (w,h):
                    raise ValueError('Embedded PNG size mismatch')
                im.load()
                # Preserve original bitmap bounds and metadata, without canvas padding.
                filename='part-%04d-%s.png' % (i,_sanitize(layer.get('name','image')))
                (target/filename).write_bytes(data)
                results.append(filename)
        report('Recovered %d independent RGBA bitmap layer(s)' % len(results))
        return {'type':'embedded_layers','parts':results,'canvas':canvas}


def _unpack_frames(jxl, target, report, allow_single=False):
    """Fallback only for real JXL animations; frames are NOT original layers."""
    from .jxl import decode_apng, find_djxl
    if allow_single and not find_djxl():
        # The Pillow plugin is still-only; do not silently use it for animation.
        raise RuntimeError('Automatic frame detection requires djxl.exe; rerun INSTALL.bat.')
    with tempfile.TemporaryDirectory(prefix='novorius-frames-') as temp:
        apng=Path(temp)/'frames.png'
        decode_apng(jxl, apng, report)
        with Image.open(apng) as im:
            initial = int(bool(im.info.get('default_image',False)))
            count = getattr(im, 'n_frames', 1) - initial
            if count < 2 and not allow_single:
                raise ValueError('This JXL has no separable layers or multiple frames. Flattened composites cannot restore originals.')
            if count > MAX_LAYERS or im.width*im.height*count > MAX_PIXELS:
                raise ValueError('Animation frame pixel limit exceeded')
            if count < 1: raise ValueError('No visible images')
            files=[]
            for i,index in enumerate(range(initial,getattr(im,'n_frames',1)),1):
                im.seek(index)
                fr = im.copy()
                name='part-%04d-frame.png'%i
                if count>1: fr=fr.convert('RGBA')
                opts={k:fr.info[k] for k in ('icc_profile','dpi') if fr.info.get(k)}
                fr.save(target/name,format='PNG',**opts)
                files.append(name)
        report('Extracted %d full animation frames (not editable source layers)'%len(files))
        return {'type':'animation_frames' if count>1 else 'single_image','parts':files,'canvas':[im.width,im.height]}


def unpack(source, output_dir, report=lambda msg: None, allow_single=False):
    """Extract independent PNG bitmaps; reject flattened stills without metadata."""
    source, dest = Path(source).resolve(), Path(output_dir).resolve()
    if not source.is_file() or source.suffix.lower() != '.jxl':
        raise ValueError('Source must be an existing JPEG XL file')
    if dest.exists():
        raise ValueError('Output directory already exists; choose a new name')
    if not dest.parent.is_dir():
        raise ValueError('Output parent folder missing')
    from .encode import is_jxl
    if not is_jxl(source):
        raise ValueError('Invalid JPEG XL signature')
    with tempfile.TemporaryDirectory(prefix='novorius-unpack-',dir=str(dest.parent)) as temp:
        temporary=Path(temp)
        # We do not reinterpret a flattened preview as a layer. For non-Novorius
        # files, only a genuine multiframe animation has more than one part.
        with source.open('rb') as signature_file:
            naked = signature_file.read(12).startswith(b'\xff\x0a')
        if naked:
            result = _unpack_frames(source, temporary, report, allow_single)
        else:
            result = _unpack_embedded(source, temporary, report)
            if result is None:
                result = _unpack_frames(source, temporary, report, allow_single)
        with open(temporary/'manifest.json','w',encoding='utf-8') as f:
            json.dump(result,f,indent=2,ensure_ascii=False)
        # Atomic directory move while parent is unchanged, no existing output overwritten.
        if dest.exists():
            raise ValueError('Output directory already exists')
        os.rename(str(temporary), str(dest))
        result['directory']=str(dest)
        return result

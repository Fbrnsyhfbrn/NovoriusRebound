"""JPEG XL output for Novorius Rebound.

Single/composite use pillow-jxl-plugin, installed with Novorius. True animated
JPEG XL uses the optional official libjxl `cjxl` CLI and APNG intermediary.
No claim of editable CDR/PSD layer or separate page storage is made.
"""
import os
import shutil
import subprocess
import tempfile
import warnings
from pathlib import Path

from PIL import Image, ImageOps, ImageSequence

INPUT_EXTENSIONS = {'.png', '.jpg', '.jpeg', '.gif', '.webp', '.tif', '.tiff', '.bmp', '.jxl'}
JXL_MAGIC = b'\x00\x00\x00\x0cJXL \x0d\x0a\x87\x0a'
MAX_TOTAL_PIXELS = 120_000_000
MAX_FRAMES = 200


def is_jxl(path):
    with open(path, 'rb') as stream:
        head = stream.read(12)
    return head.startswith(b'\xff\x0a') or head == JXL_MAGIC


def _sources(inputs, output):
    sources = [Path(source).resolve() for source in inputs]
    target = Path(output).resolve()
    if not sources or len(sources) > MAX_FRAMES:
        raise ValueError('Provide 1 to %d input images.' % MAX_FRAMES)
    if target.suffix.lower() != '.jxl':
        raise ValueError('JXL output filename must end in .jxl')
    if target.exists() or target in sources:
        raise ValueError('Output must be a new file, different from the inputs.')
    if not target.parent.is_dir():
        raise ValueError('Output directory does not exist.')
    for source in sources:
        if not source.is_file() or source.suffix.lower() not in INPUT_EXTENSIONS:
            raise ValueError('Unsupported or missing source image: '+str(source))
    return sources, target


def _read_frames(sources, mode, duration_ms, report):
    frames = []
    durations = []
    budget = 0
    for source in sources:
        open_path = source
        fallback_dir = None
        try:
            if source.suffix.lower() == '.jxl':
                if not is_jxl(source):
                    raise ValueError('Invalid JPEG XL signature: '+str(source))
                if mode == 'animation':
                    fallback_dir=tempfile.TemporaryDirectory(prefix='novorius-decode-')
                    open_path=Path(fallback_dir.name)/'input.apng'
                    from .jxl import decode_apng
                    decode_apng(source, open_path, report)
                else:
                    try:
                        import pillow_jxl  # noqa: F401; registers JPEG XL format
                    except ImportError:
                        ffmpeg=shutil.which('ffmpeg')
                        if not ffmpeg:
                            raise RuntimeError('JXL reading needs pillow-jxl-plugin (or FFmpeg).')
                        fallback_dir=tempfile.TemporaryDirectory(prefix='novorius-decode-')
                        open_path=Path(fallback_dir.name)/'input.png'
                        process=subprocess.run([ffmpeg,'-hide_banner','-loglevel','error','-nostdin',
                            '-i',str(source),'-frames:v','1',str(open_path)],
                            capture_output=True,timeout=180,
                            creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
                        if process.returncode:
                            raise RuntimeError('FFmpeg JXL decode failed: '+process.stderr.decode(errors='replace')[-2000:])
            with Image.open(open_path) as image:
                count = getattr(image, 'n_frames', 1)
                if count > 1 and mode != 'animation':
                    raise ValueError('Multi-frame input requires Animation mode: '+str(source))
                for item in ImageSequence.Iterator(image):
                    budget += item.width * item.height
                    if budget > MAX_TOTAL_PIXELS or len(frames) >= MAX_FRAMES:
                        raise ValueError('Image/frame safety limit exceeded.')
                    im = ImageOps.exif_transpose(item).convert('RGBA')
                    frames.append(im.copy())
                    durations.append(max(1, round(item.info.get("duration", duration_ms) or duration_ms)))
        finally:
            if fallback_dir is not None:
                fallback_dir.cleanup()
        report('Loaded '+source.name+': '+str(count)+' visible frame(s)')
    if not frames:
        raise ValueError('No decoded image frames.')
    return frames, durations


def _plugin_encode(image, output, quality, report):
    try:
        import pillow_jxl  # noqa: F401
    except ImportError:
        # Useful for development/non-Windows installations. The official
        # installer includes pillow-jxl-plugin for its normal still path.
        ffmpeg = shutil.which('ffmpeg')
        if not ffmpeg:
            raise RuntimeError('Static JXL encoding needs pillow-jxl-plugin or FFmpeg with libjxl.')
        temp_png = output.with_suffix('.png')
        image.save(temp_png, format='PNG')
        distance = round((100-quality)/10.0, 2)
        cmd = [ffmpeg, '-hide_banner', '-loglevel', 'error', '-nostdin',
               '-i', str(temp_png), '-frames:v', '1', '-c:v', 'libjxl',
               '-distance', str(distance), '-pix_fmt', 'rgba', str(output)]
        try:
            process=subprocess.run(cmd,capture_output=True,timeout=180,
                        creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        finally:
            if temp_png.exists(): temp_png.unlink()
        if process.returncode:
            raise RuntimeError('FFmpeg JXL encode failed: '+process.stderr.decode(errors='replace')[-2000:])
        report('Encoded static JPEG XL with FFmpeg/libjxl, distance='+str(distance))
        return 'ffmpeg/libjxl'
    # No lossless JPEG reconstruction here: the quality control must be respected.
    image.save(str(output), format='JXL', quality=quality,
               lossless=(quality == 100), lossless_jpeg=False,
               use_container=True)
    report('Encoded JPEG XL with pillow-jxl-plugin, quality='+str(quality))
    return 'pillow-jxl-plugin'


def _verify_static_image(path, size):
    try:
        import pillow_jxl
    except ImportError:
        ffprobe = shutil.which('ffprobe')
        if not ffprobe:
            raise RuntimeError('Cannot verify JXL without pillow-jxl-plugin or ffprobe.')
        import json
        probe = subprocess.run([ffprobe, '-v', 'error', '-select_streams', 'v:0',
                                '-show_entries', 'stream=width,height',
                                '-of', 'json', str(path)], capture_output=True,timeout=30)
        if probe.returncode:
            raise RuntimeError('Cannot verify JPEG XL output: '+probe.stderr.decode(errors='replace')[-1000:])
        streams=json.loads(probe.stdout)['streams']
        if not streams or (streams[0]['width'],streams[0]['height']) != size:
            raise RuntimeError('JPEG XL output dimensions did not match.')
    else:
        with Image.open(path) as verify:
            verify.load()
            if verify.size != size:
                raise RuntimeError('JPEG XL dimensions changed on verification.')


def _find_cjxl():
    exe_name = 'cjxl.exe' if os.name == 'nt' else 'cjxl'
    # Prefer bundled tool beside frozen novorius.exe, if provided by the user.
    import sys
    locations = [Path(sys.executable).resolve().parent / 'tools' / exe_name,
                 Path(sys.executable).resolve().parent / exe_name]
    if getattr(sys, 'frozen', False):
        locations.append(Path(sys.executable).resolve().parent.parent / 'tools' / exe_name)
    configured = os.environ.get('JXLNOVORIUS_CJXL')
    if configured:
        locations.insert(0, Path(configured).expanduser())
    for path in locations:
        if path.is_file():
            return str(path)
    return shutil.which('cjxl')


def create(inputs, output, mode='single', quality=95, duration_ms=200, report=lambda msg: None):
    if mode not in ('single', 'animation', 'composite', 'layered'):
        raise ValueError('Unknown JPEG XL creation mode.')
    if not 1 <= quality <= 100 or not 20 <= duration_ms <= 60000:
        raise ValueError('Quality: 1..100; frame duration: 20..60000 ms.')
    sources, output = _sources(inputs, output)
    if mode == 'single' and len(sources) != 1:
        raise ValueError('Single mode accepts exactly one input image.')
    if mode == 'animation' and len(sources) < 2:
        # An animated GIF may be one source with multiple frames, so determine
        # actual frame count in the reading step instead of rejecting early.
        pass
    with warnings.catch_warnings(), tempfile.TemporaryDirectory(prefix='novorius-jxl-') as workspace:
        warnings.simplefilter('error', Image.DecompressionBombWarning)
        frames, durations = _read_frames(sources, mode, duration_ms, report)
        size = (max(im.width for im in frames), max(im.height for im in frames))
        if size[0] * size[1] * len(frames) > MAX_TOTAL_PIXELS:
            raise ValueError('Expanded canvas pixel safety limit exceeded.')
        normalized=[]
        for im in frames:
            if im.size == size:
                normalized.append(im)
            else:
                canvas = Image.new('RGBA', size, (0, 0, 0, 0))
                canvas.alpha_composite(im)
                normalized.append(canvas)
        report('JXL create mode=%s, canvas=%sx%s, frames=%s' % (mode,*size,len(normalized)))
        stage = Path(workspace)/'output.jxl'
        encoder='cjxl' if mode=='animation' else None
        if mode == 'single':
            encoder=_plugin_encode(normalized[0], stage, quality, report)
        elif mode in ('composite', 'layered'):
            composite = Image.new('RGBA', size, (0,0,0,0))
            for im in normalized:
                composite.alpha_composite(im)
            encoder=_plugin_encode(composite, stage, quality, report)
            if mode == 'layered':
                from .layers import add_layer_payload
                preserved = Path(workspace)/'preserved.jxl'
                add_layer_payload(stage, preserved, frames, [p.stem for p in sources], report)
                stage = preserved
                report('Layered: flattened JXL preview PLUS original separable PNG images embedded in private box.')
            else:
                report('Composite layers FLATTENED; no native editable layer storage.')
        else:
            if len(normalized) < 2:
                raise ValueError('Animation requires at least 2 visible frames.')
            cjxl = _find_cjxl()
            if not cjxl:
                raise RuntimeError('Animation needs the official libjxl cjxl.exe tool. Place it next to engine\\novorius.exe (or add cjxl to PATH), then retry.')
            apng = Path(workspace)/'frames.png'
            normalized[0].save(str(apng), format='PNG', save_all=True,
                              append_images=normalized[1:], duration=durations,
                              loop=0, disposal=0, blend=0)
            # Check APNG roundtrip before invoking the encoder.
            with Image.open(apng) as check:
                if getattr(check, 'n_frames', 1) != len(normalized):
                    raise RuntimeError('Intermediate animation does not contain every frame.')
            distance = round((100-quality)/10.0, 2)
            cmd = [cjxl, str(apng), str(stage), '-d', str(distance), '-e', '7']
            report('Encoding JPEG XL animation with cjxl; frames=%d, distance=%s' % (len(normalized),distance))
            try:
                process = subprocess.run(cmd, capture_output=True, timeout=300,
                                         creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
            except (OSError, subprocess.TimeoutExpired) as exc:
                raise RuntimeError('cjxl animation encoding failed: '+str(exc)) from exc
            if process.returncode:
                raise RuntimeError('cjxl failed: '+process.stderr.decode(errors='replace')[-2000:])
        if not stage.is_file() or stage.stat().st_size == 0 or not is_jxl(stage):
            raise RuntimeError('Encoder did not produce a valid JPEG XL header.')
        if mode == 'animation':
            from .jxl import decode_apng
            verified=Path(workspace)/'verified.apng'
            decode_apng(stage, verified, report)
            with Image.open(verified) as check:
                if getattr(check, 'n_frames', 1) != len(normalized) or check.size != size:
                    raise RuntimeError('Encoded JXL frame count or dimensions mismatch.')
                for frame in ImageSequence.Iterator(check): frame.load()
        else:
            _verify_static_image(stage, size)
        created = False
        try:
            with output.open('xb') as out:
                created=True
                with stage.open('rb') as inp:
                    shutil.copyfileobj(inp, out)
        except Exception:
            if created and output.exists():
                output.unlink()
            raise
        report('Output verified and saved: '+str(output.stat().st_size)+' bytes')
        return {'width':size[0], 'height':size[1], 'frames_submitted':len(normalized),
                'mode':mode, 'format':'jxl', 'quality':quality,
                'lossless':quality==100, 'duration_ms':duration_ms if mode=='animation' else None,
                'editable_layers':mode=='layered', 'layer_type':'separate RGBA bitmap objects' if mode=='layered' else None, 'native_vector_objects':False, 'bytes':output.stat().st_size,
                'encoder':encoder}

from pathlib import Path
from PIL import Image, ImageOps, ImageSequence
import os, tempfile, warnings
from .jxl import decode, decode_apng, find_djxl
FORMATS={'png':'PNG','gif':'GIF','jpg':'JPEG','webp':'WEBP','tiff':'TIFF','bmp':'BMP','jxl':'JXL'}
def export(source, output, fmt, quality=95, backend='pillow', report=lambda message: None):
    source, output=Path(source).resolve(),Path(output).resolve()
    if fmt not in FORMATS or not 1<=quality<=100: raise ValueError('Invalid format or quality')
    if fmt == 'jxl':
        from .encode import create
        return create([source],output,'single',quality,200,report)
    if source==output or output.exists(): raise ValueError('Output must be new')
    with source.open('rb') as f: sig=f.read(12)
    if not (sig.startswith(b'\xff\x0a') or sig==b'\x00\x00\x00\x0cJXL \x0d\x0a\x87\x0a'): raise ValueError('Invalid JXL signature')
    report('Input signature validated; bytes='+str(source.stat().st_size))
    if fmt=='png' and backend!='ffmpeg':
        from .layers import unpack
        import shutil
        with tempfile.TemporaryDirectory(prefix='novorius-auto-') as temp:
            parts=Path(temp)/'parts'
            result=unpack(source,parts,report,allow_single=True)
            files=result['parts']
            if len(files)==1:
                with (parts/files[0]).open('rb') as inp, output.open('xb') as out:
                    shutil.copyfileobj(inp,out)
                result['outputs']=[str(output)]
            else:
                dest=output.with_suffix('')
                dest=dest.with_name(dest.name+'-parts')
                i=2; base=dest
                while dest.exists():
                    dest=base.with_name(base.name+'-'+str(i)); i+=1
                # Build in the destination filesystem before publishing.
                with tempfile.TemporaryDirectory(prefix='.novorius-',dir=output.parent) as staging:
                    staged=Path(staging)/'parts'; shutil.copytree(parts,staged)
                    if dest.exists(): raise FileExistsError(str(dest))
                    staged.rename(dest)
                result['outputs']=[str(dest/f) for f in files]
            result.pop('directory',None)
            result.update(format='png',quality=None,bytes=sum(Path(f).stat().st_size for f in result['outputs']),frames=len(files),source_frames=len(files))
            report('Output verified and saved; automatic PNG output: '+str(len(files))+' separate file(s)')
            return result
    with tempfile.TemporaryDirectory() as d, warnings.catch_warnings():
        warnings.simplefilter('error', Image.DecompressionBombWarning)
        if fmt=='gif' and backend in ('pillow','djxl'):
            path=decode_apng(source,Path(d)/'decoded.apng',report)
        elif backend in ('pillow','djxl') and find_djxl():
            path=decode_apng(source,Path(d)/'decoded.apng',report)
        elif backend=='pillow':
            import pillow_jxl
            path=source
        else:
            path=Path(d)/'decoded.png'; decode(source,path,backend,report)
        with Image.open(path) as im:
            n=getattr(im,'n_frames',1)-int(bool(im.info.get('default_image',False)))
            report('Source header: %sx%s, mode=%s, frames=%s' % (im.width,im.height,im.mode,n))
            if n>1 and fmt not in ('gif','webp','tiff','png'): raise ValueError('Animated input requires GIF, WebP, TIFF or PNG')
            if n*im.width*im.height>120_000_000: raise ValueError('Frame pixel budget exceeded')
            opts={k:im.info[k] for k in ('icc_profile','dpi') if im.info.get(k) and fmt in ('png','jpg','tiff','webp') and not (fmt=='webp' and k=='dpi')}
            durations=[]; frames=[]; loop=im.info.get('loop',0)
            for index in range(int(bool(im.info.get('default_image',False))),getattr(im,'n_frames',1)):
                im.seek(index)
                frame=im
                durations.append(frame.info.get('duration',100) or 100)
                frame=ImageOps.exif_transpose(frame).copy()
                if fmt in ('jpg','bmp'):
                    rgba=frame.convert('RGBA'); base=Image.new('RGB',rgba.size,'white'); base.paste(rgba,mask=rgba.getchannel('A')); frame=base
                elif fmt in ('gif','webp'): frame=frame.convert('RGBA')
                frames.append(frame)
            if fmt in ('jpg','webp'): opts['quality']=quality
            if fmt=='webp': opts['lossless']=quality==100
            if n>1:
                opts.update(save_all=True,append_images=frames[1:])
                if fmt!='tiff': opts.update(duration=durations,loop=loop)
                if fmt=='gif':
                    opts.update(duration=[max(10,round(t/10)*10) for t in durations],disposal=2,optimize=False)
            fd,tmp=tempfile.mkstemp(prefix='.novorius-',suffix='.'+fmt,dir=output.parent); os.close(fd)
            try:
                report('Encoding '+fmt.upper()+(' quality='+str(quality) if fmt in ('jpg','webp') else ' (quality not applicable)')+(' lossless=true' if fmt=='webp' and quality==100 else ''))
                frames[0].save(tmp,format=FORMATS[fmt],**opts)
                with Image.open(tmp) as check:
                    actual=getattr(check,'n_frames',1)
                    if fmt=='gif':
                        for i in range(actual): check.seek(i); check.load()
                        report('GIF verified: %d output frame(s), %d source frame(s)' % (actual,n))
                        if n>1 and actual==1: raise RuntimeError('GIF collapsed to one frame; output not saved.')
                    else: check.verify()
                # exclusive creation prevents overwriting an existing output
                with open(tmp,'rb') as inp, output.open('xb') as out:
                    import shutil; shutil.copyfileobj(inp,out)
            finally: os.unlink(tmp)
            report('Output verified and saved; bytes='+str(output.stat().st_size))
            return {'width':frames[0].width,'height':frames[0].height,'frames':actual,'source_frames':n,'format':fmt,'backend':backend,'quality':quality if fmt in ('jpg','webp') else None,'lossless':quality==100 if fmt=='webp' else None,'bytes':output.stat().st_size}

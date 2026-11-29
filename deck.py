import argparse, json, sys, traceback
from pathlib import Path
from tools.jxl import decode, find_djxl
from tools.export import export
from tools.encode import create, _find_cjxl
from tools.layers import unpack

def report(message):
    print(message, file=sys.stderr, flush=True)

def main():
    p=argparse.ArgumentParser(prog='novorius'); sub=p.add_subparsers(dest='tool',required=True)
    j=sub.add_parser('jxl'); j.add_argument('action',choices=['decode','import']); j.add_argument('input'); j.add_argument('--output',required=True); j.add_argument('--backend',choices=['pillow','djxl','ffmpeg'],default='pillow')
    job=sub.add_parser('job'); job.add_argument('directory'); job.add_argument('--backend',choices=['pillow','djxl','ffmpeg'],default='pillow')
    e=sub.add_parser('export'); e.add_argument('input'); e.add_argument('output'); e.add_argument('--format',required=True); e.add_argument('--quality',type=int,default=95); e.add_argument('--backend',choices=['pillow','djxl','ffmpeg'],default='pillow')
    c=sub.add_parser('create'); c.add_argument('output'); c.add_argument('inputs', nargs='+'); c.add_argument('--mode',choices=['single','animation','composite','layered'],default='single'); c.add_argument('--quality',type=int,default=95); c.add_argument('--duration-ms',type=int,default=200)
    u=sub.add_parser('unpack'); u.add_argument('input'); u.add_argument('output_dir')
    sub.add_parser('doctor')
    for command in (j,job,e,c,u): command.add_argument("--live",action="store_true")
    a=p.parse_args()
    emit=report if getattr(a,"live",False) else lambda message: None
    if a.tool=='unpack':
        print(json.dumps(unpack(a.input,a.output_dir,emit))); return 0
    if a.tool=='create':
        print(json.dumps(create(a.inputs,a.output,a.mode,a.quality,a.duration_ms,emit))); return 0
    if a.tool=='export':
        print(json.dumps(export(a.input,a.output,a.format,a.quality,a.backend,emit))); return 0
    if a.tool=='doctor':
        import pillow_jxl
        from PIL import Image
        print(json.dumps({'python':sys.version,'pillow':Image.__version__,'decoder':pillow_jxl.__file__,'encoder':'pillow-jxl-plugin','animation_encoder':_find_cjxl(),'animation_decoder':find_djxl()})); return 0
    if a.tool=='job':
        d=Path(a.directory).resolve(); log=d/'result.txt'
        try:
            src=(d/'input.txt').read_text(encoding='utf-16').strip('\r\n')
            info=unpack(src,d/'parts',emit,allow_single=True)
            log.write_text('OK\n'+json.dumps(info),encoding='utf-16'); return 0
        except Exception:
            detail=traceback.format_exc()
            log.write_text(detail,encoding='utf-16'); emit(detail); return 1
    print(json.dumps(decode(a.input,a.output,a.backend,emit))); return 0

if __name__=='__main__':
    try: sys.exit(main())
    except Exception as e: print('JXL NOVORIUS:',e,file=sys.stderr); sys.exit(1)

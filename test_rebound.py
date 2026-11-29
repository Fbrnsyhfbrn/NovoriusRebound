import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'engine'))
from tools.encode import create, is_jxl, _find_cjxl

class Rebound(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        Image.new('RGBA',(48,32),(255,30,30,180)).save(self.root/'one.png')
        im=Image.new('RGBA',(48,32),(0,0,0,0))
        for x in range(20):
            for y in range(10):
                im.putpixel((x,y),(0,130,240,255))
        im.save(self.root/'two.png')

    def test_single_jxl_creates_file_and_does_not_overwrite(self):
        out=self.root/'output.jxl'
        result=create([self.root/'one.png'],out,quality=100)
        self.assertTrue(is_jxl(out))
        self.assertEqual(result['mode'],'single')
        self.assertEqual(result['frames_submitted'],1)
        self.assertTrue(result['lossless'])
        self.assertFalse(result['editable_layers'])
        self.assertEqual(result['bytes'],out.stat().st_size)
        original=out.read_bytes()
        with self.assertRaises(ValueError):
            create([self.root/'two.png'],out,quality=99)
        self.assertEqual(original,out.read_bytes())

    def test_composite_flattens_layers(self):
        out=self.root/'composite.jxl'
        result=create([self.root/'one.png',self.root/'two.png'],out,mode='composite',quality=100)
        self.assertTrue(is_jxl(out))
        self.assertEqual(result['frames_submitted'],2)
        self.assertFalse(result['editable_layers'])
        self.assertEqual(result['mode'],'composite')
        if shutil.which('ffmpeg'):
            png=self.root/'flattened.png'
            p=subprocess.run(['ffmpeg','-hide_banner','-v','error','-nostdin','-i',str(out),'-frames:v','1',str(png)],capture_output=True)
            self.assertEqual(p.returncode,0,p.stderr.decode(errors='replace'))
            with Image.open(png) as im:
                self.assertEqual(im.size,(48,32))
                self.assertEqual(im.convert('RGBA').getpixel((0,0)),(0,130,240,255))

    def test_animation_requires_real_encoder_or_outputs_multi_frame(self):
        out=self.root/'animation.jxl'
        if not _find_cjxl():
            with self.assertRaisesRegex(RuntimeError,'cjxl'):
                create([self.root/'one.png',self.root/'two.png'],out,mode='animation')
            self.assertFalse(out.exists())
        else:
            result=create([self.root/'one.png',self.root/'two.png'],out,mode='animation')
            self.assertEqual(result['frames_submitted'],2)
            self.assertTrue(is_jxl(out))
            djxl=shutil.which('djxl')
            if djxl:
                png=self.root/'animation.apng'
                process=subprocess.run([djxl,str(out),str(png)],capture_output=True)
                self.assertEqual(process.returncode,0,process.stderr.decode(errors='replace'))
                with Image.open(png) as im:
                    self.assertEqual(getattr(im,'n_frames',1),2)

    def test_rejects_bad_inputs_and_parameters(self):
        with self.assertRaisesRegex(ValueError,'Single mode'):
            create([self.root/'one.png',self.root/'two.png'],self.root/'a.jxl',mode='single')
        with self.assertRaisesRegex(ValueError,'duration'):
            create([self.root/'one.png'],self.root/'a.jxl',duration_ms=2)
        jxl_source=self.root/'existing.jxl'
        jxl_source.write_bytes(b'\xff\x0a')
        with self.assertRaisesRegex(ValueError,'new file'):
            create([jxl_source],jxl_source)
        with self.assertRaisesRegex(ValueError,'requires at least'):
            create([self.root/'one.png'],self.root/'a.jxl',mode='animation')

    def test_cli_create(self):
        out=self.root/'cli.jxl'
        result=subprocess.run([sys.executable,str(ROOT/'engine/deck.py'),'create',str(out),str(self.root/'one.png'),'--quality','100','--live'],capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stderr)
        data=json.loads(result.stdout)
        self.assertEqual(data['format'],'jxl')
        self.assertIn('Output verified and saved',result.stderr)

if __name__=='__main__': unittest.main()

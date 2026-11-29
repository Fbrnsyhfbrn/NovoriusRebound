"""Regression tests for JXL Rebound v0.8.0 independent bitmap layers."""
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'engine'))
from tools.encode import create
from tools.layers import CUSTOM_TYPE, _boxes, unpack

class Layered80(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.folder = Path(self.tmp.name)
        a = Image.new('RGBA', (36, 24), (255, 12, 0, 145))
        a.save(self.folder/'background.png')
        b = Image.new('RGBA', (16, 12), (0, 0, 0, 0))
        b.putpixel((2, 3), (11, 120, 233, 255))
        b.save(self.folder/'logo.png',dpi=(300,150))
        self.a, self.b = self.folder/'background.png', self.folder/'logo.png'

    def _create(self):
        result=create([self.a, self.b],self.folder/'editable.jxl',mode='layered',quality=100)
        self.assertEqual(result['mode'],'layered')
        self.assertTrue(result['editable_layers'])
        return self.folder/'editable.jxl'

    def test_lossless_separate_images_and_original_dimensions(self):
        src = self._create()
        output = self.folder/'unpacked'
        result = unpack(src,output)
        self.assertEqual(result['type'],'embedded_layers')
        self.assertEqual(result['canvas'],[36,24])
        self.assertEqual(len(result['parts']),2)
        self.assertEqual(json.loads((output/'manifest.json').read_text())['type'],'embedded_layers')
        with Image.open(output/result['parts'][0]) as im:
            self.assertEqual(im.size,(36,24))
            self.assertEqual(im.getpixel((0,0)),(255,12,0,145))
        with Image.open(output/result['parts'][1]) as im:
            self.assertEqual(im.size,(16,12))
            self.assertAlmostEqual(im.info['dpi'][0],300,places=1)
            self.assertAlmostEqual(im.info['dpi'][1],150,places=1)
            self.assertEqual(im.getpixel((2,3)),(11,120,233,255))
            self.assertEqual(im.getpixel((15,11)),(0,0,0,0))
        with src.open('rb') as f:
            self.assertEqual([kind for kind,_,_ in _boxes(f)], [b'ftyp',CUSTOM_TYPE,b'jxlc'])
        # Verify ordinary JXL preview still decodes through an independent
        # libjxl-backed reader, when available on the runner.
        if shutil.which('ffmpeg'):
            p=subprocess.run(['ffmpeg','-hide_banner','-v','error','-threads','1',
                              '-i',str(src),'-frames:v','1','-update','1',
                              str(self.folder/'preview.png')],timeout=15,capture_output=True)
            self.assertEqual(p.returncode,0,p.stderr.decode(errors='replace')[-2000:])
            with Image.open(self.folder/'preview.png') as im:
                self.assertEqual(im.size,(36,24))

    def test_old_flattened_composite_must_not_claim_recovery(self):
        out=self.folder/'old.jxl'
        create([self.a,self.b],out,mode='composite',quality=100)
        def one_frame(source,output,report):
            Image.new('RGBA',(36,24),(1,2,3,255)).save(output,format='PNG')
            return output
        with patch('tools.jxl.decode_apng',side_effect=one_frame):
            with self.assertRaisesRegex(ValueError,'Flattened composites cannot restore originals'):
                unpack(out,self.folder/'should-not-exist')
        self.assertFalse((self.folder/'should-not-exist').exists())

    def test_preserved_mode_refuses_overwrite(self):
        out=self._create()
        digest=hashlib.sha256(out.read_bytes()).hexdigest()
        with self.assertRaisesRegex(ValueError,'new file'):
            create([self.a,self.b],out,mode='layered')
        unpack(out,self.folder/'split')
        with self.assertRaisesRegex(ValueError,'already exists'):
            unpack(out,self.folder/'split')
        self.assertEqual(digest,hashlib.sha256(out.read_bytes()).hexdigest())

    def test_unpacked_animation_frames_are_not_claimed_as_editable_layers(self):
        fake=self.folder/'animation.jxl'
        fake.write_bytes(b'\xff\x0a' + bytes(60))
        def write_apng(source, output, report):
            frames=[Image.new('RGBA',(10,8),(i*55,0,0,255)) for i in range(4)]
            frames[0].save(output,'PNG',save_all=True,append_images=frames[1:],
                           duration=[100]*4,loop=0)
            return output
        with patch('tools.jxl.decode_apng', side_effect=write_apng):
            result=unpack(fake,self.folder/'frames')
        self.assertEqual(result['type'],'animation_frames')
        self.assertEqual(len(result['parts']),4)

    def test_cli_layered_create_unpack(self):
        output=self.folder/'cli.jxl'
        cmd=[sys.executable,str(ROOT/'engine/deck.py')]
        create_proc=subprocess.run(cmd+['create',str(output),str(self.a),str(self.b),
             '--mode','layered','--quality','100'],capture_output=True,text=True,timeout=30)
        self.assertEqual(create_proc.returncode,0,create_proc.stderr)
        self.assertTrue(json.loads(create_proc.stdout)['editable_layers'])
        extract_proc=subprocess.run(cmd+['unpack',str(output),str(self.folder/'cli-parts')],
              capture_output=True,text=True,timeout=30)
        self.assertEqual(extract_proc.returncode,0,extract_proc.stderr)
        self.assertEqual(len(json.loads(extract_proc.stdout)['parts']),2)

if __name__ == '__main__':
    unittest.main()

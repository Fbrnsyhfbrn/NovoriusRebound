import sys,tempfile,unittest,subprocess,shutil
from pathlib import Path
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'engine'))
from tools.export import export,FORMATS
from tools.encode import is_jxl
class Exports(unittest.TestCase):
 def test_formats(self):
  with tempfile.TemporaryDirectory() as d:
   for fmt in FORMATS:
    with self.subTest(fmt=fmt):
     p=Path(d)/('image.'+fmt)
     export(ROOT/'tests/fixtures/alpha_lossless.jxl',p,fmt,95,'ffmpeg')
     if fmt=='jxl':
      self.assertTrue(is_jxl(p))
      if shutil.which('ffprobe'):
       result=subprocess.run(['ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=width,height','-of','csv=p=0',str(p)],capture_output=True,text=True,check=True)
       self.assertIn('40',result.stdout); self.assertIn('24',result.stdout)
     else:
      with Image.open(p) as im: self.assertEqual(im.size,(40,24)); self.assertEqual(im.format,FORMATS[fmt]); im.load()
     with self.assertRaises(ValueError): export(ROOT/'tests/fixtures/alpha_lossless.jxl',p,fmt,95,'ffmpeg')
 def test_corrupt(self):
  with tempfile.TemporaryDirectory() as d:
   with self.assertRaises(ValueError): export(ROOT/'tests/fixtures/invalid.jxl',Path(d)/'bad.gif','gif',95,'ffmpeg')
if __name__=='__main__': unittest.main()

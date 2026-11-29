import sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'engine'))
from tools.export import export
class Gif(unittest.TestCase):
 def test_five_frames(self):
  with tempfile.TemporaryDirectory() as d:
   src=Path(d)/'a.jxl'; src.write_bytes(b'\xff\x0a'); out=Path(d)/'a.gif'
   def fake(source,output,report):
    frames=[Image.new('RGBA',(16,16),c) for c in ['red','blue','green','yellow','purple']]
    frames[0].save(output,format='PNG',save_all=True,append_images=frames[1:],duration=[80,120,160,200,240],loop=0)
    return output
   with patch('tools.export.decode_apng',side_effect=fake):
    result=export(src,out,'gif')
   self.assertEqual(result['frames'],5)
   with Image.open(out) as im:
    self.assertEqual(im.n_frames,5)
    self.assertEqual(im.info['loop'],0)
    for i,t in enumerate([80,120,160,200,240]):
     im.seek(i); self.assertEqual(im.info['duration'],t)
 def test_no_decoder(self):
  with tempfile.TemporaryDirectory() as d:
   src=Path(d)/'a.jxl'; src.write_bytes(b'\xff\x0a'); out=Path(d)/'a.gif'
   with patch('tools.jxl.find_djxl',return_value=None):
    with self.assertRaisesRegex(RuntimeError,'djxl.exe'): export(src,out,'gif')
   self.assertFalse(out.exists())

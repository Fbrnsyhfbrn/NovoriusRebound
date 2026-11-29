import sys,tempfile,unittest,subprocess,json
from pathlib import Path
from unittest.mock import patch
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'engine'))
from tools.export import export
from tools.layers import unpack
class Auto81(unittest.TestCase):
 def test_real_layered_export(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d); src=ROOT/'examples/novorius-demo-layered.jxl'
   a=export(src,p/'demo.png','png'); b=export(src,p/'demo.png','png')
   self.assertEqual(len(a['outputs']),3); self.assertEqual(len(b['outputs']),3)
   self.assertNotEqual(a['outputs'],b['outputs']); self.assertFalse((p/'demo.png').exists())
   for f, original in zip(a['outputs'], sorted((ROOT/'examples').glob('*.png'))):
    with Image.open(f) as im, Image.open(original) as ref: self.assertEqual(im.mode,'RGBA'); self.assertEqual(im.size,ref.size); im.load()
 def test_job_real_layered(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d); (p/'input.txt').write_text(str(ROOT/'examples/novorius-demo-layered.jxl'),encoding='utf-16')
   # Run the actual job entry point with a stub for the unused encoder dependency if unavailable.
   from deck import main
   with patch.object(sys,'argv',['deck','job',d]): self.assertEqual(main(),0)
   self.assertEqual(len(list((p/'parts').glob('part-*.png'))),3)
 def test_single_and_animation_dispatch(self):
  for n in (1,3):
   with tempfile.TemporaryDirectory() as d:
    p=Path(d); src=p/'input.jxl'; src.write_bytes(b'\xff\x0a'+bytes(40))
    def decoder(source,out,report):
     frames=[Image.new('RGBA',(12,8),(i*50,0,0,255)) for i in range(n)]
     frames[0].save(out,format='PNG',save_all=n>1,append_images=frames[1:],duration=100)
     return out
    with patch('tools.jxl.find_djxl',return_value='mock-djxl'),patch('tools.jxl.decode_apng',side_effect=decoder):
     result=export(src,p/'output.png','png')
    self.assertEqual(len(result['outputs']),n)
    self.assertEqual((p/'output.png').exists(),n==1)
 def test_ui_no_duplicate_controls(self):
  s=(ROOT/'host/DockerUI.cs').read_text()
  self.assertNotIn('unpackButton',s); self.assertNotIn('corelButton',s)
  self.assertIn('SelectedIndex==2?"layered"',s); self.assertIn('foreach(string part in parts)',s)
if __name__=='__main__': unittest.main()

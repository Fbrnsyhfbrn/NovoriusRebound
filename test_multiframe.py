import sys, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'engine'))
from tools.encode import _read_frames
from tools.jxl import decode_apng
class MultiFrame(unittest.TestCase):
    def test_jxl_animation_routes_to_djxl_and_preserves_timing(self):
        with tempfile.TemporaryDirectory() as d:
            src=Path(d)/'input.jxl'; src.write_bytes(b'\xff\x0a')
            def fake_decode(source, output, report):
                a=Image.new('RGBA',(10,10),'red'); b=Image.new('RGBA',(10,10),'blue')
                a.save(output,format='PNG',save_all=True,append_images=[b],duration=[80,240],loop=0)
            with patch('tools.jxl.decode_apng',side_effect=fake_decode) as decoder:
                frames,times=_read_frames([src],'animation',200,lambda _:None)
                decoder.assert_called_once()
                self.assertEqual(len(frames),2)
                self.assertEqual(times,[80,240])
                self.assertEqual(frames[1].getpixel((0,0)),(0,0,255,255))
    def test_missing_decoder_fails_clearly(self):
        with patch('tools.jxl.find_djxl',return_value=None):
            with self.assertRaisesRegex(RuntimeError,'djxl.exe'):
                decode_apng('input.jxl','output.apng')

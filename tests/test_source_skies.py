import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
import source_skies as s
class SkyTests(unittest.TestCase):
    def test_header(self):
        self.assertEqual(s.dimensions(b"#?RADIANCE\nFORMAT=32-bit_rle_rgbe\n\n-Y 2048 +X 4096\n"),[4096,2048])
        for raw in (b"jpeg",b"#?RADIANCE\n-Y 1024 +X 2048\n"):
            with self.assertRaises(ValueError):s.dimensions(raw)
    def test_provider(self):
        row={"url":"https://dl.polyhaven.org/file/test.hdr","md5":"0"*32,"size":100}
        self.assertEqual(s.select({"hdri":{"4k":{"hdr":row}}}),row)
        for bad in ({**row,"url":"https://other.example/test.hdr"},{**row,"size":0},{**row,"md5":"bad"}):
            with self.assertRaises(ValueError):s.select({"hdri":{"4k":{"hdr":bad}}})

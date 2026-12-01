import sys,unittest,struct,zlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
import skin_microdetail as s
class SkinMicrodetailTests(unittest.TestCase):
    def test_repeatable_valid_varied_maps(self):
        maps=s.generate(64)
        self.assertEqual(maps,s.generate(64))
        self.assertEqual(len(maps),3)
        for name,png in maps.items():
            self.assertEqual(png[:8],b"\x89PNG\r\n\x1a\n")
            self.assertEqual(struct.unpack_from(">II",png,16),(64,64))
            pos=8;data=b""
            while pos<len(png):
                n,kind=struct.unpack_from(">I4s",png,pos)
                if kind==b"IDAT":data+=png[pos+8:pos+8+n]
                pos+=12+n
            raw=zlib.decompress(data)
            self.assertEqual(len(raw),64*(1+64*3))
            self.assertGreater(len(set(raw)),10)

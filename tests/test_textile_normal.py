import sys,unittest,struct,zlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
import stage_character
class TextileMapTests(unittest.TestCase):
    def test_periodic_rgb_normal(self):
        a=stage_character.weave_normal();self.assertEqual(a,stage_character.weave_normal())
        self.assertEqual(a[:8],b"\x89PNG\r\n\x1a\n")
        self.assertEqual(struct.unpack_from(">II",a,16),(256,256))
        offset=8;payload=b""
        while offset<len(a):
            n,kind=struct.unpack_from(">I4s",a,offset);data=a[offset+8:offset+8+n]
            self.assertEqual(struct.unpack_from(">I",a,offset+8+n)[0],zlib.crc32(kind+data)&0xffffffff)
            if kind==b"IDAT":payload+=data
            offset+=12+n
        rows=zlib.decompress(payload);stride=1+256*3
        self.assertEqual(len(rows),256*stride)
        self.assertEqual(rows[:stride],rows[8*stride:9*stride])
        self.assertEqual(rows[1:4],rows[25:28])
        self.assertNotEqual(rows[1:4],rows[7:10])

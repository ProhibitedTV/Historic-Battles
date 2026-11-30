import json,struct,sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
import art
class ArtTests(unittest.TestCase):
    def test_orders(self):
        self.assertGreaterEqual(len(art.work_orders(art.studio.episode_folder("009-teutoburg-forest"))),12)
    def test_invalid_glb(self):
        with tempfile.TemporaryDirectory() as t:
            path=Path(t)/"bad.glb";path.write_bytes(b"bad")
            with self.assertRaises(ValueError): art.glb(path)
    def test_container_structure(self):
        doc=json.dumps({"asset":{"version":"2.0"},"meshes":[{}],"scenes":[{}],"materials":[{}]}).encode()
        doc+=b" "*(-len(doc)%4)
        chunks=struct.pack("<I4s",len(doc),b"JSON")+doc+struct.pack("<I4s",4,b"BIN\x00")+b"1234"
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/"test.glb";p.write_bytes(struct.pack("<4sII",b"glTF",2,12+len(chunks))+chunks)
            self.assertEqual(art.glb(p)["meshes"],1)
if __name__=="__main__": unittest.main()

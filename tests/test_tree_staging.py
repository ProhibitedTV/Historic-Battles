import sys,unittest,tempfile,json,struct
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
import forest_candidates,survey_cinematic
class TreeStagingTests(unittest.TestCase):
    def test_geometry_copy_and_texture_extraction(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);b=p/"bark";b.mkdir()
            for name in ("basecolor.png","normal.png","roughness.png"):(b/name).write_bytes(b"\x89PNG\r\n\x1a\n"+name.encode())
            src=p/"original.glb";dst=p/"geometry.glb"
            forest_candidates.glb(src,forest_candidates.tree(308,10,100),b)
            self.assertTrue(survey_cinematic.stage_tree(src,dst,p/"maps"))
            def doc(f):
                raw=f.read_bytes();n=struct.unpack_from("<I",raw,12)[0];return json.loads(raw[20:20+n])
            original=doc(src);result=doc(dst)
            self.assertEqual(original["accessors"],result["accessors"])
            self.assertEqual(original["meshes"],result["meshes"])
            self.assertNotIn("images",result)
            for f in b.iterdir():self.assertEqual(f.read_bytes(),(p/"maps"/f.name).read_bytes())

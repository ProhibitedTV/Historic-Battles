import sys,tempfile,unittest,math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
import forest_candidates,studio,art
class ForestTests(unittest.TestCase):
    def test_native_geometry_and_resume(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t);r=forest_candidates.build(p,2,100)
            self.assertEqual(len(r["trees"]),2)
            self.assertEqual(art.glb(p/r["trees"][0]["file"])["materials"],2)
            self.assertGreater(r["trees"][0]["triangles"],1000)
            self.assertEqual(r,forest_candidates.build(p,2,100))
            self.assertNotEqual(r["trees"][0]["sha256"],r["trees"][1]["sha256"])
    def test_uvs(self):
        wood,leaves=forest_candidates.tree(308,10,100)
        for s in (wood,leaves):
            self.assertEqual(len(s.p),len(s.uv))
        self.assertGreater(max(v[1] for v in wood.uv),1)
    def test_smooth_radial_normals_and_curved_leaf_blades(self):
        wood,leaves=forest_candidates.tree(308,10,100)
        self.assertEqual(len(leaves.p),100*6*3)
        self.assertEqual(len(leaves.n),len(leaves.p))
        self.assertNotEqual(wood.n[0],wood.n[1])
        for n in wood.n+leaves.n:
            self.assertAlmostEqual(sum(v*v for v in n),1.0,places=6)
        self.assertEqual(len(set(leaves.p[:18])),7)

    def test_byte_only_tree_staging(self):
        import survey_cinematic
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);src=root/"src";src.mkdir();(src/"nested").mkdir();(src/"nested"/"asset.bin").write_bytes(b"asset");(src/".godot").mkdir()
            with patch("shutil.copystat",side_effect=PermissionError("DrvFS")):
                survey_cinematic.copy_tree_bytes(src,root/"dst")
            self.assertEqual((root/"dst"/"nested"/"asset.bin").read_bytes(),b"asset")
            self.assertFalse((root/"dst"/".godot").exists())

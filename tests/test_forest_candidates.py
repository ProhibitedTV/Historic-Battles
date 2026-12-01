import sys,tempfile,unittest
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

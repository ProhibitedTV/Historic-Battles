import sys, unittest,math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
import forest_candidates as f
class IrregularTreeTests(unittest.TestCase):
    def test_same_geometry_budget_and_deterministic_variation(self):
        for seed in range(308,314):
            base=f.tree(seed,12.5,100)
            new=f.irregular_tree(seed,12.5,100)
            again=f.irregular_tree(seed,12.5,100)
            self.assertEqual([len(x.p) for x in new],[len(x.p) for x in base])
            self.assertEqual(new[0].p,again[0].p)
            self.assertNotEqual(new[0].p,base[0].p)
            self.assertTrue(all(math.isfinite(x) for s in new for p in s.p for x in p))
            self.assertTrue(all(abs(sum(x*x for x in n)-1)<1e-5 for s in new for n in s.n))
            self.assertEqual(len(new[1].p),100*6*3)

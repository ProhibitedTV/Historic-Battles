import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
from wrap_envelope import regularize,metrics
class WrapEnvelopeTests(unittest.TestCase):
    def test_outward_only_open_grid(self):
        raw=[[.22,.22,.48,.22],[.22,.22,.22,.22],[.22,.22,.22,.22]]
        out=regularize(raw,.035);m=metrics(raw,out)
        self.assertTrue(all(b>=a for x,y in zip(raw,out) for a,b in zip(x,y)))
        self.assertLessEqual(m["conditioned_max_adjacent_radial_step_m"],.035000001)
        self.assertEqual(out[0][2],.48)
        self.assertEqual(out,regularize(out,.035))
    def test_reject_invalid(self):
        for rows in ([],[[float("nan")]],[[.2],[.3,.4]]):
            with self.assertRaises(ValueError):regularize(rows)
if __name__=="__main__":unittest.main()

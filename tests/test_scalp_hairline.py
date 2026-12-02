import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
from scalp_hairline import boundary,edge_factor
class HairlineTests(unittest.TestCase):
    def test_front_profile(self):
        h=1.7
        levels=[boundary(i/1000.,-.06,h) for i in range(-100,101)]
        self.assertGreater(max(levels)-min(levels),.010)
        self.assertLess(max(levels)-min(levels),.021)
        self.assertNotEqual(boundary(.05,-.06,h),boundary(-.05,-.06,h))
        self.assertAlmostEqual(boundary(.05,.05,h),h-.155)
    def test_taper(self):
        self.assertEqual(edge_factor(-.001),0.)
        self.assertAlmostEqual(edge_factor(.006),.5)
        self.assertEqual(edge_factor(.012),1.)

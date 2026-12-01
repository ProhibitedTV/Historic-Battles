import sys,tempfile,unittest
from pathlib import Path
import importlib.util
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
if not all(importlib.util.find_spec(name) for name in ("numpy","PIL")):
    raise unittest.SkipTest("Dedicated native bark workflow installs numpy and Pillow")
import numpy as np
import species_bark as b,studio
class SpeciesBarkTests(unittest.TestCase):
    def test_periodic_fields(self):
        for name in b.REFERENCES:
            maps,_=b.fields(name,128)
            self.assertTrue(all(np.isfinite(a).all() and a.min()>=0 and a.max()<=1 for a in maps.values()))
            n=maps["normal"]*2-1
            np.testing.assert_allclose(np.linalg.norm(n,axis=-1),1,atol=1e-10)
            h=maps["height"]
            self.assertLess(np.mean(abs(h[:,-1]-h[:,0])),3*np.mean(abs(np.diff(h,axis=1))))
            self.assertLess(np.mean(abs(h[-1]-h[0])),3*np.mean(abs(np.diff(h,axis=0))))
    def test_seal_and_species_difference(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)/"bark";r=b.build(root,128)
            self.assertFalse(r["photographic"]);self.assertFalse(r["production_approved"])
            self.assertGreater(r["species"]["oak"]["height_std"],3*r["species"]["beech"]["height_std"])
            for name,row in r["species"].items():
                for f,h in row["files"].items():self.assertEqual(studio.digest(root/name/f),h)

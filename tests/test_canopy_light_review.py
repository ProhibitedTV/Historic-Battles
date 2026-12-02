import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
import canopy_light_review as c
class CanopyReviewTests(unittest.TestCase):
    def test_native_contract(self):
        r={"policy":"canopy-light-v1","ambient":.86,"angular_distance_deg":1.15,"ssao_intensity":1.35,"ssil_radius":2.4,"sun_energy":1.0,"exposure":1.0,"fog_density":.0045,"sky_unchanged":True,"visual_approved":False,"before":{"ambient":1.15,"angular_distance_deg":3.5,"ssao_intensity":1.6,"ssil_radius":3.0}}
        c.validate_native(r)
        for key in ("ambient","sun_energy","exposure","fog_density"):
            with self.subTest(key=key):
                with self.assertRaises(ValueError):c.validate_native(dict(r,**{key:99}))

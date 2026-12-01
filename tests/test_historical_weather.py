import math,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
import historical_weather as h
class HistoricalWeatherTests(unittest.TestCase):
    def test_profiles_are_source_bound(self):
        a=h.load("overcast");b=h.load("storm")
        self.assertEqual(a["source_sha256"],b["source_sha256"])
        self.assertFalse(a["historical_approved"])
        self.assertLess(b["render"]["sun_energy"],a["render"]["sun_energy"])
        self.assertGreater(b["render"]["wetness"],a["render"]["wetness"])
        with self.assertRaises(ValueError):h.load("exact-ancient-weather")
    def test_native_receipt(self):
        p=h.load("storm");r=dict(p["render"])
        e=math.radians(r["solar_elevation"]);a=math.radians(r["solar_azimuth"])
        r.update(visible_rain=True,rain_instances=3200,puddles={"count":0,"rim_samples":0,"minimum_rim_clearance_m":0.0},sky_shader="res://historical_overcast.gdshader",sky_ambient=True,leaf_wetness=r["wetness"],sun_vector=[math.sin(a)*math.cos(e),math.sin(e),-math.cos(a)*math.cos(e)])
        h.validate_native(p,r)
        r["sun_vector"]=[0,1,0]
        with self.assertRaises(ValueError):h.validate_native(p,r)

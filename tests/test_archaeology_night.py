import importlib.util,json,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location("archaeology_night",ROOT/"tools/archaeology_night.py")
a=importlib.util.module_from_spec(spec);spec.loader.exec_module(a)
class ArchaeologyNightTests(unittest.TestCase):
    def test_measured_record_identity(self):
        records=json.loads((a.RESEARCH/"measured-art-inputs.json").read_text(encoding="utf-8"))["records"]
        textiles=[r for r in records if r["id"].startswith("textile-")]
        self.assertEqual(len(textiles),2)
        self.assertEqual({r["yarn_diameter_mm"] for r in textiles},{.7,.8})
        for r in textiles:
            for axis in ("warp","weft"):
                lo,hi=r[axis+"_pitch_mm"]
                self.assertGreater(lo,0);self.assertGreaterEqual(hi,lo)
    def test_shader_parameter_type(self):
        scene=(ROOT/"engine/art/domestic/post_built_house/post_built_house.tscn").read_text()
        self.assertEqual(scene.count("shader_parameter/base_color = Vector3("),4)
        self.assertNotIn("shader_parameter/base_color = Color(",scene)

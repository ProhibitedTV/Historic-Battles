import json,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
import neutral_crowd_fixture as crowd

class CrowdWitnessTests(unittest.TestCase):
    def fixture(self):
        r={"triangles":1200,"width":1800,"height":30}
        a={"triangles":1200,"vertices":1800,"samples":30,"count":40000}
        b={"instances":40000,"cells":625,"cell_m":16.0,"max_transform_error":0,"max_custom_error":0,
            "cpu_per_frame_transform_updates":0,"custom_data":True,"shared_material_clock":True}
        m={"instances":40000,"rendered_primitives":48000000,"draw_calls":625,"video_memory_bytes":1024,
            "frame_samples_ms":[10.0]*8}
        return r,a,b,m
    def log(self,a,b,m):
        return "\n".join(tag+" "+json.dumps(value) for tag,value in
            (("NEUTRAL_CROWD_ASSET",a),("NATIVE_SPATIAL_VAT",b),("NEUTRAL_CROWD_METRICS",m)))
    def test_native_witness(self):
        r,a,b,m=self.fixture()
        result=crowd.validate(self.log(a,b,m),r,40000,16.0)
        self.assertEqual(result["asset_triangle_inventory"],48000000)
        self.assertEqual(result["median_frame_interval_ms"],10.0)
    def test_reject_missing_or_changed_instances(self):
        r,a,b,m=self.fixture()
        b["instances"]=39999
        with self.assertRaises(ValueError):crowd.validate(self.log(a,b,m),r,40000,16.0)
        with self.assertRaises(ValueError):crowd.validate("",r,40000,16.0)
    def test_reject_missing_render_metrics(self):
        r,a,b,m=self.fixture()
        m["draw_calls"]=0
        with self.assertRaises(ValueError):crowd.validate(self.log(a,b,m),r,40000,16.0)

    def test_foreground_witness(self):
        row={"actors":1,"bones":65,"changed_bones":4,"projected_height_px":400,"minimum_distance_m":3.2,"in_front_of_camera":True}
        log="CHARACTER_CLOTH_BOUND 1\nCHARACTER_WEAVE_NORMAL_BOUND\nCHARACTER_SKIN_SCATTER_BOUND\n"
        self.assertEqual(crowd.validate_foreground(log+"NEUTRAL_FOREGROUND "+json.dumps(row)),row)
        row["changed_bones"]=0
        with self.assertRaises(ValueError):crowd.validate_foreground(log+"NEUTRAL_FOREGROUND "+json.dumps(row))
        with self.assertRaises(ValueError):crowd.validate_foreground("NEUTRAL_FOREGROUND "+json.dumps(row))

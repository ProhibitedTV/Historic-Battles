import json,sys,unittest,struct
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
import woodland_population as w, production_quality as q
class PopulationTests(unittest.TestCase):
    def fixture(self):
        src={};tiers=[];batches=[]
        for tier,(count,low,high) in w.TIERS.items():
            h=("a" if tier=="mid" else "b")*64
            src[tier]={"record":{"triangles":high},"vat_sha256":h,"sampling_sha256":"c"*64,"sole_support":{"samples":60,"feet":[[0]*3,[0]*3]}}
            tiers.append(dict(tier=tier,count=count,triangles_per_mesh=high,triangle_inventory=count*high,vat_sha256=h,layout_sha256="d"*64,max_rest_root_error_m=0,minimum_tree_root_distance_m=2.1,sole_samples=60,sole_vertices=[3,3],max_sole_gap_m=.02,max_sole_penetration_m=0))
            batches.append(dict(instances=count,max_transform_error=0,max_custom_error=0,cpu_per_frame_transform_updates=0))
        report=dict(foreground_actors=1,shared_film_clock=True,coverage_samples=60,occlusion_verified=False,tiers=tiers,minimum_in_frustum=[12,24],maximum_height_fraction=[.15,.06],rendered_primitives=100000,draw_calls=50,video_memory_bytes=100000)
        return src,report,batches
    def log(self,r,b):
        return "\n".join(["NATIVE_SPATIAL_VAT "+json.dumps(x) for x in b]+["NATIVE_WOODLAND_POPULATION "+json.dumps(r)])
    def test_accept_and_fail(self):
        s,r,b=self.fixture()
        self.assertEqual(w.validate_native(self.log(r,b),s,60)["distinct_approved_identities"],0)
        for key,value in (("coverage_samples",1),("minimum_in_frustum",[1,24]),("maximum_height_fraction",[.15,.5]),("shared_film_clock",False)):
            with self.subTest(key=key),self.assertRaises(ValueError):w.validate_native(self.log(dict(r,**{key:value}),b),s,60)
        r["tiers"][0]["vat_sha256"]="f"*64
        with self.assertRaises(ValueError):w.validate_native(self.log(r,b),s,60)
    def test_stationary_bilateral_source(self):
        vertices=[[-.2,0,.1],[-.2,.01,0],[-.2,.02,-.1],[.2,0,.1],[.2,.01,0],[.2,.02,-.1],[0,1,0]]
        raw=bytes(len(vertices)*2*16)
        result=w.sole_support(vertices,raw,len(vertices),2)
        self.assertEqual([len(f) for f in result["feet"]],[3,3])
        changed=bytearray(raw);struct.pack_into("<f",changed,len(vertices)*16,.02)
        with self.assertRaises(ValueError):w.sole_support(vertices,changed,len(vertices),2)
    def test_no_implicit_production_promotion(self):
        with self.assertRaisesRegex(ValueError,"Populated woodland"):
            q.validate({"population":{}},None,60,1920,1080)

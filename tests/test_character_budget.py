import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
import character_budget as b

class CharacterBudgetTests(unittest.TestCase):
    def assets(self):
        counts={"full":60000,"middle":8000,"far":1000,"distant":128}
        return {k:{"tier":k,"triangles":counts[k],"animation":v["animation"],"estimated_resident_bytes":1024**2,"facial_detail":True,"authored_materials":True} for k,v in b.PROFILES.items()}
    def actor(self,i,px,focus=False,distance=40,featured=False):
        return {"id":f"extra-{i}","max_screen_height_px":px,"min_camera_distance_m":distance,"featured":featured,"in_focus":focus,"assets":{k:k for k in b.PROFILES}}
    def test_full_scale_abstract_inventory(self):
        rows=[self.actor(i,200 if i<24 else 80 if i<184 else 24 if i<2184 else 8) for i in range(40000)]
        result=b.allocate(rows,self.assets())
        self.assertEqual(result["status"],"estimated-budget-pass")
        self.assertEqual(result["population"],40000)
        self.assertEqual(result["tiers"],{"full":24,"middle":160,"far":2000,"distant":37816})
        self.assertEqual(result["unique_assets"],4)
        self.assertFalse(result["native_gpu_verified"])
    def test_focus_and_nearness_cannot_be_demoted(self):
        self.assertEqual(b.tier(self.actor(0,3,True)),"full")
        self.assertEqual(b.tier(self.actor(0,3,distance=6)),"full")
        self.assertEqual(b.tier(self.actor(0,3,featured=True)),"full")
        result=b.allocate([self.actor(i,10,True) for i in range(33)],self.assets())
        self.assertEqual(result["tiers"]["full"],33)
        self.assertEqual(result["status"],"over-budget")
    def test_bad_asset_and_duplicate_rejected(self):
        row=self.actor(0,200)
        assets=self.assets();assets["full"]["facial_detail"]=False
        with self.assertRaises(ValueError):b.allocate([row],assets)
        with self.assertRaises(ValueError):b.allocate([row,row],self.assets())
    def test_screen_thresholds_and_invalid_measurement(self):
        self.assertEqual([b.tier(self.actor(0,n)) for n in (180,60,16,15)],["full","middle","far","distant"])
        with self.assertRaises(ValueError):b.tier(self.actor(0,float("nan")))

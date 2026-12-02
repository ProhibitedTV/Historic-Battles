import array,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
import editorial_continuity as e
class EditorialContinuityTests(unittest.TestCase):
    def test_anchor_and_pace(self):
        a=dict(position_m=[1,2.015,3],ground_m=2,slope_deg=2,candidate_index=1,yaw_deg=0)
        wide=dict(preview_pacing=True,composition=dict(paced=True,travel_m=5,path_distance_m=5.2,duration_s=2))
        e.validate_cut(wide,dict(directed_anchor=a),dict(directed_anchor=a),60)
        with self.assertRaises(ValueError):e.validate_cut(wide,dict(directed_anchor=a),dict(directed_anchor=dict(a,yaw_deg=1)),60)
        with self.assertRaises(ValueError):e.validate_cut(dict(wide,preview_pacing=False),dict(directed_anchor=a),dict(directed_anchor=a),60)
    def test_sound_cut(self):
        rows=[dict(frames=12)]*3;n=36*e.SPF
        w=array.array("h",[1000])*(2*n);l=array.array("h",[0])*(2*n)
        mix=e.mix_perspective(w,l,rows)
        self.assertEqual(len(mix),2*n)
        self.assertEqual((mix[0],mix[-1]),(750,480))
        self.assertLessEqual(max(abs(mix[i]-mix[i-2]) for i in range(2,len(mix))),1)
        with self.assertRaises(ValueError):e.mix_perspective(w,l[:-1],rows)

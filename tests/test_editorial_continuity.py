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

    def test_performance_cut(self):
        def pose(frame,h):
            return dict(performance_frame=frame,sample_seconds=2*frame/120,source_duration_s=2,clip="neutral",bone_count=32,pose_sha256=h*64)
        a,b,c=pose(0,"a"),pose(60,"b"),pose(120,"c")
        reports=[dict(edit_clock=dict(start_frame=0,end_frame=60,first_pose={},last_pose={})),dict(edit_clock=dict(start_frame=60,end_frame=120,first_pose=a,last_pose=b)),dict(edit_clock=dict(start_frame=120,end_frame=180,first_pose=b,last_pose=c))]
        self.assertEqual(e.validate_performance(reports,60)["boundary_pose_sha256"],"b"*64)
        reports[2]["edit_clock"]["first_pose"]=dict(b,pose_sha256="d"*64)
        with self.assertRaises(ValueError):e.validate_performance(reports,60)

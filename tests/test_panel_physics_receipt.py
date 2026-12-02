import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from panel_cache_export import PIN,validate_physics

class PanelPhysicsReceiptTests(unittest.TestCase):
    def setUp(self):
        self.r={'source_sha256':PIN,'technical_pass':True,'settling_pass':True,'publication_approved':False,
                'fps':30,'motion_start':256,'motion_end':400,'gait_mode':True,
                'standing_dressing_joint_error_m':1e-7,'dressing_transition_frames':[46,135],
                'dressing_transition_max_body_intersections':0,'dressing_transition_max_self_intersections':0,
                'samples':[{'frame':i,'body_intersections':0,'self_intersections':0,
                            'rms_velocity_m_s':.001,'maximum_velocity_m_s':.01} for i in range(1,401)]}
    def test_complete_measured_dressing_and_playback(self):
        self.assertEqual(validate_physics(self.r),(256,400))
    def test_asserted_pass_cannot_hide_settling_intersection(self):
        self.r['samples'][249]['body_intersections']=1
        self.r['dressing_transition_max_body_intersections']=1
        with self.assertRaisesRegex(ValueError,'settling'):validate_physics(self.r)
    def test_missing_dressing_frame_is_rejected(self):
        self.r['samples'].pop(90)
        with self.assertRaisesRegex(ValueError,'dressing'):validate_physics(self.r)
    def test_false_contact_summary_is_rejected(self):
        self.r['samples'][90]['self_intersections']=1
        with self.assertRaisesRegex(ValueError,'summary'):validate_physics(self.r)
    def test_nonfinite_correspondence_is_rejected(self):
        self.r['standing_dressing_joint_error_m']=float('nan')
        with self.assertRaisesRegex(ValueError,'correspondence'):validate_physics(self.r)
    def test_a_single_playback_intersection_is_rejected(self):
        self.r['samples'][320]['body_intersections']=1
        with self.assertRaisesRegex(ValueError,'Penetrating'):validate_physics(self.r)

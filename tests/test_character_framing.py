import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
from survey_cinematic import validate_character_framing
class CharacterFramingTests(unittest.TestCase):
    def test_full_body(self):
        c=dict(physical=False,ground_clearance_m=1.1,camera_distance_m=4.42,head_uv=[.5,.21],foot_uv=[.5,.79],framing="full-body",coverage_samples=60,minimum_frame_margin=.2,projected_height_fraction=.58)
        f=dict(far_enabled=True,distance_m=6.5)
        validate_character_framing(c,f,False,True)
        for field,value in (("foot_uv",[.5,.98]),("minimum_frame_margin",.01),("coverage_samples",1),("projected_height_fraction",.2),("camera_distance_m",2.8)):
            with self.subTest(field=field),self.assertRaises(ValueError):
                validate_character_framing(dict(c,**{field:value}),f,False,True)
    def test_original_portrait(self):
        validate_character_framing(dict(physical=False,ground_clearance_m=1.0,camera_distance_m=2.82,head_uv=[.5,.2]),dict(far_enabled=True,distance_m=4.2),False,False)

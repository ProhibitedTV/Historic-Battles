import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
import produce
class FilmTimingTests(unittest.TestCase):
    def test_editorial_hold(self):
        self.assertEqual(produce.shot_frames({"hold_seconds":40},12),1200)
        self.assertEqual(produce.shot_frames({"hold_seconds":4},12),375)
        self.assertEqual(produce.shot_frames({"hold_seconds":40},1,True),45)
        self.assertEqual(produce.shot_frames({"audio_mode":"ambient","hold_seconds":20},1),600)
    def test_ambient_contract(self):
        shot={"audio_mode":"ambient","hold_seconds":20,"text":"","heading":"Atmosphere","direction":"No narration","sound_bed":"assets/sound/wind.wav"}
        produce.validate_audio_treatment(shot)
        shot["text"]="Unexpected speech"
        with self.assertRaises(ValueError):produce.validate_audio_treatment(shot)
    def test_isolated_output(self):
        self.assertEqual(produce.output_name("episode","cinematic",False,"4k"),"episode-cinematic-4k")
        self.assertEqual(produce.output_name("episode","preview",True),"episode-smoke")

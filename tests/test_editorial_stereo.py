import sys,tempfile,unittest,wave
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
import editorial_stereo as stereo,editorial_clock,studio,produce

class StereoReceiptTests(unittest.TestCase):
    def test_receipt_round_trip_contains_compatibility(self):
        clock=editorial_clock.compile_plan(studio.episode_folder("009-teutoburg-forest"))
        clock["samples"]=1600
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"mix.wav"
            with wave.open(str(p),"wb") as f:
                f.setparams((2,2,48000,0,"NONE","not compressed"));f.writeframes(bytes(6400))
            compatibility={"audio_reused":True,"score_brief_changed":True}
            expected=stereo.mix_receipt("key",clock,"a"*64,"b"*64,compatibility,p)
            rec=p.with_suffix(".json");produce.write_json(rec,expected)
            self.assertEqual(studio.read(rec),expected)
            self.assertEqual(studio.read(rec)["audio_clock_compatibility"],compatibility)
            stereo.verify_pcm(p,clock)

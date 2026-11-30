import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
import asr
class ASRTests(unittest.TestCase):
    def test_score(self):
        self.assertEqual(asr.score("Varus, Rome!","varus rome"),1)
        self.assertLess(asr.score("Varus Rome","other words"),0.8)
    def test_alignment(self):
        shot={"text":"Rome fell."}
        row={"words":[{"word":"Rome","start":0.1,"end":0.5},{"word":"fell.","start":0.5,"end":0.8}]}
        self.assertEqual(asr.cues(shot,row,10),[(10.1,10.8,"Rome fell.")])
        self.assertEqual(asr.cues({"text":"different"},row,10),[])

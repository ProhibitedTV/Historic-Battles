import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
import production_quality as q,render_finish as f
class MatchedRenderFinishing(unittest.TestCase):
    def receipt(self,frames):
        return {"runtime":{"settings":f.SETTINGS,"taa":True,"debanding":True,"warmup_frames":frames},"warmup_discarded":frames,"crf":f.CRF}
    def test_exact_commissioned_warmup(self):
        q.validate_finishing(self.receipt(16))
        q.validate_finishing(self.receipt(64),64)
        for receipt,expected in ((self.receipt(64),16),(self.receipt(16),64),(self.receipt(32),32)):
            with self.assertRaises(ValueError):q.validate_finishing(receipt,expected)
        changed=self.receipt(64);changed["warmup_discarded"]=16
        with self.assertRaises(ValueError):q.validate_finishing(changed,64)

import io,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
import frame_audit as a
class FrameAuditTests(unittest.TestCase):
    def test_counts_motion_and_clipping(self):
        first=bytes([40,180])*(a.PIXELS//2)
        second=bytes([41,181])*(a.PIXELS//2)
        report=a.inspect(io.BytesIO(first+second),2)
        self.assertEqual(report["frames"],2)
        self.assertEqual(report["mean_adjacent_delta"],1)
        self.assertEqual(report["longest_repeat_transitions"],0)
    def test_reject_blank_truncated_frozen_and_wrong_count(self):
        good=bytes([40,180])*(a.PIXELS//2)
        for raw,count in ((bytes(a.PIXELS),1),(good+b"bad",2),(good*17,17),(good,2),(good*2,1)):
            with self.subTest(count=count,length=len(raw)):
                with self.assertRaises(ValueError):a.inspect(io.BytesIO(raw),count)

    def test_exposure_failure_identifies_rejected_picture(self):
        good=bytes([40,180])*(a.PIXELS//2)
        flat=bytes([74])*a.PIXELS
        with self.assertRaises(a.FrameExposureError) as failure:
            a.inspect(io.BytesIO(good+flat),2)
        self.assertEqual(failure.exception.index,1)
        self.assertIn("mean luma 74.000, standard deviation 0.000",str(failure.exception))

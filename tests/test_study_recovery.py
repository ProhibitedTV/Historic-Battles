"""Targeted render-cache recovery; synthetic bytes are not video evidence."""
import sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
import film_pipeline as f,produce
class StudyRecoveryTests(unittest.TestCase):
    def test_invalid_receipt_preserved_and_valid_neighbor_untouched(self):
        with tempfile.TemporaryDirectory() as tmp:
            work=Path(tmp);study=work/"studies"/"shot-a";study.mkdir(parents=True)
            clip=study/"survey-study.mp4";clip.write_bytes(b"fixture")
            produce.seal(clip,"key")
            (study/"acceptance.json").write_text("broken")
            neighbor=work/"studies"/"shot-b";neighbor.mkdir()
            other=neighbor/"survey-study.mp4";other.write_bytes(b"keep")
            with patch.object(f,"video_only"),patch.object(f.production_quality,"verify",side_effect=ValueError("receipt missing")):
                self.assertFalse(f.reusable_study({},clip,"key",24,1920,1080))
            saved=f.preserve_failed_study(work,study)
            self.assertEqual(saved,work/"recovery"/"shot-shot-a-0001")
            self.assertEqual((saved/"acceptance.json").read_text(),"broken")
            self.assertEqual((saved/"survey-study.mp4").read_bytes(),b"fixture")
            self.assertFalse(study.exists());self.assertEqual(other.read_bytes(),b"keep")
            study.mkdir();self.assertEqual(f.preserve_failed_study(work,study).name,"shot-shot-a-0002")
            self.assertIsNone(f.preserve_failed_study(work,study))
    def test_complete_receipt_reused(self):
        with tempfile.TemporaryDirectory() as tmp:
            clip=Path(tmp)/"survey-study.mp4";clip.write_bytes(b"fixture");produce.seal(clip,"key")
            with patch.object(f,"video_only"),patch.object(f.production_quality,"verify"):
                self.assertTrue(f.reusable_study({},clip,"key",24,1920,1080))
                self.assertFalse(f.reusable_study({},clip,"other-key",24,1920,1080))
    def test_recovery_rejects_unexpected_namespace(self):
        with tempfile.TemporaryDirectory() as tmp:
            work=Path(tmp);source=work/"voice";source.mkdir()
            with self.assertRaises(ValueError):f.preserve_failed_study(work,source)

import io
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import editorial_picture_audit as audit
import frame_audit


class PictureAuditTests(unittest.TestCase):
    def setUp(self):
        self.picture = bytes((35, 175)) * (frame_audit.PIXELS // 2)
        self.slate = bytes((36,)) * frame_audit.PIXELS
        self.report = {
            "fps": 30, "frames": 4, "shots": [
                {"shot": "test-picture", "status": "unapproved-candidate", "frames": 2,
                 "start_frame": 0, "end_frame_exclusive": 2},
                {"shot": "test-slate", "status": "missing-scene", "frames": 2,
                 "start_frame": 2, "end_frame_exclusive": 4},
            ],
        }

    def test_gray_frame_in_picture_stays_distinct_from_expected_slate(self):
        shots, stills = audit.inspect(io.BytesIO(self.picture + self.slate * 3), self.report)
        self.assertEqual(shots[0]["gray_plate_frames"], 1)
        self.assertEqual(shots[0]["first_exposure_flag_frame"], 1)
        self.assertEqual(shots[1]["gray_plate_frames"], 2)
        self.assertEqual(shots[1]["first_exposure_flag_frame"], 2)
        self.assertEqual(stills, [self.slate, self.slate])

    def test_rejects_insufficient_and_excess_frames(self):
        for number in (3, 5):
            with self.subTest(number=number), self.assertRaises(ValueError):
                audit.inspect(io.BytesIO(self.picture * number), self.report)

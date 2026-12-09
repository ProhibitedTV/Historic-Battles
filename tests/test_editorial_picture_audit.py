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

    def test_freeze_ranges_include_trailing_runs_and_use_editorial_clock(self):
        limit = frame_audit.MAX_REPEAT
        alternate = bytes((175, 35)) * (frame_audit.PIXELS // 2)
        length = limit + 2
        self.report["shots"][0].update(frames=length, end_frame_exclusive=length)
        self.report["shots"][1].update(shot="second-picture", status="unapproved-candidate",
                                       start_frame=length, frames=2 * length + 1,
                                       end_frame_exclusive=3 * length + 1)
        self.report["frames"] = 3 * length + 1
        footage = self.picture * length + self.picture * length + alternate + self.picture * length
        shots, _ = audit.inspect(io.BytesIO(footage), self.report)
        self.assertEqual(shots[0]["freeze_ranges"], [
            {"start_frame": 0, "end_frame_exclusive": length}])
        self.assertEqual(shots[1]["freeze_ranges"], [
            {"start_frame": length, "end_frame_exclusive": 2 * length},
            {"start_frame": 2 * length + 1, "end_frame_exclusive": 3 * length + 1}])
        self.assertEqual(shots[1]["freeze_frames"], 2 * length)
        self.assertEqual(shots[1]["longest_repeat_transitions"], limit + 1)
        self.assertEqual(shots[1]["changed_transitions"], 2)

    def test_threshold_and_shot_boundaries_do_not_create_false_freezes(self):
        length = frame_audit.MAX_REPEAT + 1
        self.report["shots"][0].update(frames=length, end_frame_exclusive=length)
        self.report["shots"][1].update(start_frame=length, frames=length,
                                       end_frame_exclusive=2 * length)
        self.report["frames"] = 2 * length
        shots, _ = audit.inspect(io.BytesIO(self.picture * (2 * length)), self.report)
        for shot in shots:
            self.assertEqual(shot["longest_repeat_transitions"], length - 1)
            self.assertEqual(shot["freeze_ranges"], [])
            self.assertEqual(shot["freeze_frames"], 0)

from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import closing_reflection as closing
import studio


class ClosingReflectionTests(unittest.TestCase):
    def test_order_binds_exact_shot_and_cut(self):
        clock, row = closing.order(studio.episode_folder("009-teutoburg-forest"))
        self.assertEqual(clock["fps"], 30)
        self.assertEqual(row["start_frame"] + closing.CUTS[-1], row["end_frame_exclusive"])
        self.assertEqual(closing.CUTS, (0, 334, 621, 1050))
        self.assertEqual(row["audio_mode"], "sparse")
        self.assertEqual(row["sources"], ["paterculus"])

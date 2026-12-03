import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import closing_reflection
import placeholder_day
import studio


class PlaceholderDayTests(unittest.TestCase):
    def test_only_fresh_missing_shots_are_commissioned(self):
        clock, _ = closing_reflection.order(studio.episode_folder("009-teutoburg-forest"))
        plan = placeholder_day.make_plan(clock, "a" * 40, "workday", {"terrain": "b" * 64}, "c" * 64)
        self.assertEqual(plan["resolution"], [3840, 2160])
        self.assertEqual(plan["render_order"], ["closing-reflection", "regional-landscape", "storm-world"])
        self.assertEqual(plan["candidate_frames_planned"], 3450)
        self.assertEqual(len(plan["other_slots"]), 23)
        self.assertEqual(plan["maximum_scratch_bytes"], 48541827072)
        self.assertFalse(plan["reuse_prior_picture"])
        self.assertEqual([row["editorial_look"] for row in plan["landscapes"]],
                         ["regional-depth", "storm-separation"])
        self.assertTrue(all(row["irregular_trees"] for row in plan["landscapes"]))

    def test_regional_retake_only_budgets_its_own_frames(self):
        clock, _ = closing_reflection.order(studio.episode_folder("009-teutoburg-forest"))
        plan = placeholder_day.make_plan(clock, "a" * 40, "retake", {}, "b" * 64, "regional-landscape")
        self.assertEqual(plan["render_order"], ["regional-landscape"])
        self.assertEqual(plan["candidate_frames_planned"], 1050)
        self.assertEqual(len(plan["other_slots"]), 25)
        self.assertEqual(len(plan["landscapes"]), 1)

    def test_regional_capture_refuses_changed_forest_before_generation(self):
        import tempfile
        from unittest.mock import patch

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            forest = root / "fresh-placeholder-2026-12-03-workday" / "source-forest"
            forest.mkdir(parents=True)
            (forest / "forest.json").write_text("{}")
            with patch.object(placeholder_day.forest_candidates, "build") as build:
                with self.assertRaisesRegex(ValueError, "cache changed"):
                    placeholder_day.stage_forest(root / "retake", root / "bark", reuse_workday=True)
                build.assert_not_called()

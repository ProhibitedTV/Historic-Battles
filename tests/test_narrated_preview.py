import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
import narrated_preview as p

class NarratedPreviewTests(unittest.TestCase):
    def test_window_and_unique_views(self):
        clock={"fps":30,"sample_rate":48000,"samples_per_frame":1600,"samples":1600000,"shots":[{"shot":"survey-return","start_frame":0,"end_frame_exclusive":1000,"start_sample":0,"end_sample_exclusive":1600000}]}
        row={"id":p.LINE,"status":"measured-english","shot":"survey-return","start_sample":161001,"end_sample_exclusive":800001,"sha256":"test","caption_timing":"asr-word-timed"}
        draft={"samples":1600000,"placements":[row]}
        w=p.make_window(clock,draft)
        self.assertEqual((w["start_frame"],w["end_frame_exclusive"]),(55,546))
        rows=p.shot_plan(w["frames"],120)
        self.assertEqual(sum(r["frames"] for r in rows),491)
        self.assertEqual(len(set(r["view"] for r in rows)),len(rows))
        with self.assertRaises(ValueError):p.shot_plan(1000,120)
        draft["placements"].append({**row,"id":"other"})
        with self.assertRaises(ValueError):p.make_window(clock,draft)
    def test_caption_rebase(self):
        s="1\n00:00:01,000 --> 00:00:02,000\nBefore\n\n2\n00:00:04,000 --> 00:00:05,500\nInside\n"
        result=p.excerpt_captions(s,90,180)
        self.assertIn("00:00:01,000 --> 00:00:02,500",result)
        self.assertNotIn("Before",result)
        with self.assertRaises(ValueError):p.excerpt_captions(s,135,180)
    def test_short_shot_partition(self):
        self.assertEqual(sum(r["frames"] for r in p.shot_plan(25)),25)
        with self.assertRaises(ValueError):p.shot_plan(11)

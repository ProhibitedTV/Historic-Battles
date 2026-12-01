import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
import survey_cinematic as s
class NativeTimeoutTests(unittest.TestCase):
    def test_default_and_software_budget(self):
        self.assertEqual(s.render_timeout(28,15),420)
        self.assertEqual(s.render_timeout(28,75),2100)
        self.assertEqual(s.render_timeout(76,75),5700)
    def test_invalid_budget(self):
        for count,seconds in [(0,15),(28,14),(28,91),(28,"bad")]:
            with self.assertRaises(ValueError):s.render_timeout(count,seconds)

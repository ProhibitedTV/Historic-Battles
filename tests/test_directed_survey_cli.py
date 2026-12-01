import subprocess,sys,unittest
from pathlib import Path
class SurveyCommandTests(unittest.TestCase):
    def test_directed_flags_exposed(self):
        tool=Path(__file__).resolve().parents[1]/"tools"/"survey_cinematic.py"
        help_text=subprocess.check_output([sys.executable,str(tool),"--help"],text=True)
        for flag in ("--paced","--full-body","--directed-continuity"):
            self.assertIn(flag,help_text)

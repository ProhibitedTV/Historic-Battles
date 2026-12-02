"""Prevent invalid leading-dot numbers in domestic scene property values."""
import re,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]/"engine/art/domestic"
class DomesticSceneSyntaxTests(unittest.TestCase):
    def test_serialized_number_syntax(self):
        for path in ROOT.rglob("*.tscn"):
            for line in path.read_text().splitlines():
                if "=" in line and not line.lstrip().startswith("["):
                    self.assertIsNone(re.search(r"(?<![\w.])[-+]?\.[0-9]",line.split("=",1)[1]),str(path)+": "+line)

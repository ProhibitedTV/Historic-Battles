"""Source and confidence checks for period prop candidates."""
import json,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
FOLDER=ROOT/"battles/rome/009-teutoburg-forest/research"

class PeriodPropEvidence(unittest.TestCase):
    def test_sources_and_candidates(self):
        doc=json.loads((FOLDER/"period-prop-evidence.json").read_text())
        sources={x["id"]:x for x in doc["sources"]}
        self.assertEqual(len(sources),5)
        self.assertEqual(sources["london-92.22-10"]["object_id"],"92.22/10")
        self.assertEqual(sources["cleveland-1988-40"]["object_id"],"1988.40")
        self.assertEqual(sources["met-1989-281-87"]["object_id"],"1989.281.87")
        self.assertEqual({a["id"] for a in doc["assets"]},{"aquila-study","signum-study","bronze-vessel-study"})
        for row in doc["assets"]:
            self.assertTrue(row["sources"] and set(row["sources"])<=sources.keys())
            self.assertTrue(row["presence"] and row["appearance"] and row["unknown"] and row["shot_candidate"])
            self.assertFalse(row["historical_approved"])
            self.assertFalse(row["visual_approved"])
        self.assertFalse(doc["publication_approved"])
        self.assertEqual(doc["held"][0]["id"],"transport-harness")
        roster=json.loads((FOLDER/"roman-legion-roster.json").read_text())
        for row in roster["formations"][:3]:
            for key in ("emblem","standard_color","shield_design","uniform_color"):
                self.assertIsNone(row[key])
if __name__=="__main__":unittest.main()

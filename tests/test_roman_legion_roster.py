"""Regression checks for the Roman evidence ledger, not historical proof."""
import json
import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
PATH=ROOT/"battles/rome/009-teutoburg-forest/research/roman-legion-roster.json"

class RomanRosterTest(unittest.TestCase):
    def setUp(self):
        self.data=json.loads(PATH.read_text(encoding="utf-8"))
    def test_sources_and_unique_identities(self):
        sources={s["id"] for s in self.data["sources"]}
        self.assertEqual(len(sources),len(self.data["sources"]))
        for key in ("formations","people"):
            rows=self.data[key]
            self.assertEqual(len(rows),len({r["id"] for r in rows}))
            for r in rows:
                self.assertTrue(r["source_ids"])
                self.assertTrue(set(r["source_ids"])<=sources)
    def test_unknown_unit_data_not_promoted(self):
        units={r["id"]:r for r in self.data["formations"]}
        for n in ("XVII","XVIII","XIX"):
            r=units["legio-"+n]
            for k in ("commander","cognomen","emblem","standard_color","shield_design","uniform_color","actual_strength"):
                self.assertIsNone(r[k])
        self.assertEqual(units["aux-cohorts"]["count"],6)
        self.assertEqual(units["aux-alae"]["count"],3)
        people={r["id"]:r for r in self.data["people"]}
        self.assertEqual(people["caelius"]["legion"],"XVIII")
        for k in ("eggius","ceionius","vala","aius","fabricius","privatus","thiaminus"):
            self.assertIsNone(people[k]["legion"])
        self.assertEqual(people["aius"]["status"],"site-inscription-event-unconfirmed")
        self.assertEqual(people["asprenas"]["status"],"outside-destroyed-army")
        self.assertEqual(people["stertinius"]["status"],"later-context")
        self.assertFalse(self.data["publication_approved"])
        self.assertFalse(any(r["portrait_approved"] for r in people.values()))

if __name__=="__main__":
    unittest.main()

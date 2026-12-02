import copy,json,sys,unittest,tempfile,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"tools"))
import equipment_evidence as e
class EquipmentEvidenceTests(unittest.TestCase):
    def setUp(self):
        self.data=json.loads((ROOT/"battles/rome/009-teutoburg-forest/research/equipment-evidence.json").read_text(encoding="utf-8"))
    def test_actual_ledger(self):
        self.assertGreaterEqual(e.validate(self.data)["sources"],10)
        self.assertEqual(e.validate(self.data)["approved_assets"],0)
    def test_unacquired_reference_rejected(self):
        self.data["reviewed_visual_references"][0]["source"]="harnecker-2008"
        with self.assertRaises(ValueError):e.validate(self.data)
    def test_reference_cannot_approve_asset(self):
        self.data["reviewed_visual_references"][0]["production_approved"]=True
        with self.assertRaises(ValueError):e.validate(self.data)
    def test_missing_locator_rejected(self):
        self.data["reviewed_visual_references"][0]["locator"]=""
        with self.assertRaises(ValueError):e.validate(self.data)
    def test_exact_original(self):
        source=next(s for s in self.data["sources"] if s["id"]=="rost-wilbers-2010")
        with tempfile.TemporaryDirectory() as td:
            f=Path(td)/"source.pdf";f.write_bytes(b"fixture")
            source["receipt"].update(bytes=7,sha256=hashlib.sha256(b"fixture").hexdigest())
            self.assertEqual(e.verify_original(self.data,source["id"],f),source["receipt"]["sha256"])
            f.write_bytes(b"changed")
            with self.assertRaises(ValueError):e.verify_original(self.data,source["id"],f)

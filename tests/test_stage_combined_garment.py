import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import stage_combined_garment as garment


class CombinedGarmentIntakeTests(unittest.TestCase):
    def test_invalid_archive_never_publishes_stage(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            invalid = root / "invalid.zip"
            invalid.write_bytes(b"not the sealed archive")
            out = root / "actor"
            with self.assertRaisesRegex(ValueError, "changed pinned content"):
                garment.stage(invalid, invalid, out)
            self.assertFalse(out.exists())

    def test_native_sync_rejects_wrong_frame_inventory_or_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            record = {
                "frames": 145,
                "joints": 163,
                "maximum_joint_error_m": 0.00000955,
                "publication_approved": False,
                "tangents": True,
            }
            log = root / "native-actor.log"
            log.write_text(f"NATIVE_CLOTH_ACTOR {json.dumps(record)}\n", encoding="utf-8")
            self.assertEqual(garment.native_sync(root), record)
            for update in ({"frames": 144}, {"joints": 162}, {"maximum_joint_error_m": 0.000011}):
                with self.subTest(update=update):
                    log.write_text(f"NATIVE_CLOTH_ACTOR {json.dumps({**record, **update})}\n", encoding="utf-8")
                    with self.assertRaisesRegex(ValueError, "Invalid native actor"):
                        garment.native_sync(root)

    def test_verify_requires_every_pinned_playback_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / garment.ACTOR).write_bytes(b"altered actor")
            with self.assertRaisesRegex(ValueError, "changed pinned content"):
                garment.verify_stage(root)


if __name__ == "__main__":
    unittest.main()

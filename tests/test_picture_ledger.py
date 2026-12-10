import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import picture_ledger as ledger
import editorial_assembly as assembly


class PictureLedgerTests(unittest.TestCase):
    def setUp(self):
        self.clock = {"episode": "fixture", "fps": 30, "frames": 60, "shots": [
            {"shot": name, "chapter": "chapter", "start_frame": i * 30,
             "end_frame_exclusive": (i + 1) * 30, "evidence_label": "candidate",
             "required_assets": ["asset"], "sources": ["source"]}
            for i, name in enumerate(("first", "second"))]}
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)

    def package(self, name, shot, content):
        folder = self.root / name
        folder.mkdir()
        video = folder / "picture.mp4"
        video.write_bytes(content)
        digest = assembly.sha(video)
        key = assembly.plan_key(self.clock)
        revision = "a" * 40
        receipt = folder / "receipt.json"
        receipt.write_text(json.dumps({"shot": shot, "source_revision": revision,
            "video_sha256": digest, "frames": 30, "fps": 30, "editorial_sha256": key}))
        manifest = folder / "media.json"
        manifest.write_text(json.dumps({"schema": 1, "editorial_sha256": key, "clips": {
            shot: {"shot": shot, "status": "unapproved-candidate", "path": video.name,
                   "sha256": digest, "source_revision": revision, "receipt_path": receipt.name,
                   "receipt_sha256": assembly.sha(receipt)}}}))
        return manifest

    def test_resolution_counts_unique_shots_not_versions(self):
        first = self.package("hd", "first", b"hd")
        second = self.package("uhd", "first", b"uhd")
        copy = self.package("copy", "first", b"uhd")
        other = self.package("other", "second", b"other")
        with patch.object(assembly, "probe", side_effect=[
            (1920, 1080, "30/1", 30), (3840, 2160, "30/1", 30),
            (1920, 1080, "30/1", 30)]) as probe:
            result = ledger.ledger(self.clock, [first, second, copy, other], verify_media=True)
        self.assertEqual(probe.call_count, 3)
        self.assertIn("60 candidate frames across 2 shots", result)
        self.assertIn("30 frames have a matching UHD-encoded candidate; 30 frames have HD-only", result)
        self.assertIn("1920x1080, 3840x2160", result)
        self.assertIn("not proof of native rendering", result)

    def test_unprobed_inventory_is_explicit_and_missing_count_is_exact(self):
        manifest = self.package("only", "first", b"fixture")
        with patch.object(assembly, "probe") as probe:
            result = ledger.ledger(self.clock, [manifest])
        probe.assert_not_called()
        self.assertIn("30 frames lack candidates", result)
        self.assertIn("were not probed", result)

    def test_mismatched_media_rejected_even_with_matching_receipt(self):
        manifest = self.package("bad", "first", b"fixture")
        for info in ((3840, 2160, "30/1", 29), (1920, 1080, "24/1", 30),
                     (1280, 720, "30/1", 30)):
            with self.subTest(info=info), patch.object(assembly, "probe", return_value=info):
                with self.assertRaisesRegex(ValueError, "Wrong candidate media clock"):
                    ledger.ledger(self.clock, [manifest], verify_media=True)

    def test_tampered_picture_rejected(self):
        manifest = self.package("bad", "first", b"fixture")
        (manifest.parent / "picture.mp4").write_bytes(b"changed")
        with patch.object(assembly, "probe") as probe:
            with self.assertRaisesRegex(ValueError, "Candidate hash mismatch"):
                ledger.ledger(self.clock, [manifest], verify_media=True)
            probe.assert_not_called()

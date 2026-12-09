import json
import tempfile
import unittest
import wave
from pathlib import Path

import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import editorial_assembly as assembly
import stage_editorial_packages as staging


class EditorialPackageTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.plan = {
            "episode": "fixture", "fps": 30, "frames": 3, "samples": 4800,
            "shots": [
                {"shot": name, "chapter": "test", "start_frame": i,
                 "end_frame_exclusive": i + 1, "evidence_label": "synthetic"}
                for i, name in enumerate(("base-clip", "extra-clip", "missing-clip"))
            ],
        }
        self.clock = assembly.plan_key(self.plan)

    def manifest(self, folder, shot, audio=False, mix_clock=None):
        root = self.root / folder
        root.mkdir()
        picture = root / "clip.mp4"
        picture.write_bytes(f"fixture picture {shot}".encode())
        clip = {
            "shot": shot, "status": "unapproved-candidate", "source_revision": "c" * 40,
            "path": picture.name, "sha256": assembly.sha(picture), "receipt_path": "clip.json",
        }
        evidence = root / clip["receipt_path"]
        evidence.write_text(json.dumps({
            "shot": shot, "source_revision": clip["source_revision"], "video_sha256": clip["sha256"],
            "frames": 1, "fps": 30, "editorial_sha256": self.clock,
        }), encoding="utf-8")
        clip["receipt_sha256"] = assembly.sha(evidence)
        manifest = {"schema": 1, "editorial_sha256": self.clock, "clips": {shot: clip}}
        if audio:
            for name, channels in (("narration", 1), ("mix", 2)):
                path = root / f"{name}.wav"
                with wave.open(str(path), "wb") as pcm:
                    pcm.setparams((channels, 2, 48000, 0, "NONE", "not compressed"))
                    pcm.writeframes(bytes(self.plan["samples"] * channels * 2))
                manifest[name] = {"path": path.name, "sha256": assembly.sha(path)}
            evidence = root / "mix.json"
            evidence.write_text(json.dumps({
                "editorial_sha256": mix_clock or self.clock,
                "narration_sha256": manifest["narration"]["sha256"], "mix_sha256": manifest["mix"]["sha256"],
                "samples": self.plan["samples"], "channels": 2, "publication_approved": False,
                "score_sha256": "a" * 64,
            }), encoding="utf-8")
            manifest["mix"].update(receipt_path=evidence.name, receipt_sha256=assembly.sha(evidence))
        (root / "unreferenced.txt").write_text("leave behind", encoding="utf-8")
        path = root / "media.json"
        path.write_text(json.dumps(manifest), encoding="utf-8")
        return path, assembly.sha(path)

    def test_stages_only_bound_media_and_retains_stock_schedule(self):
        base = self.manifest("base", "base-clip", audio=True)
        extra = self.manifest("extra", "extra-clip")
        out = self.root / "staged"
        report = staging.stage(self.plan, base, [extra], out)
        self.assertEqual((report["candidate_shots"], report["candidate_frames"], report["missing_frames"]), (2, 2, 1))
        self.assertFalse(report["publication_approved"])
        merged = json.loads((out / "media.json").read_text(encoding="utf-8"))
        self.assertEqual(assembly.schedule(self.plan, merged, out)["candidate_shots"], 2)
        self.assertEqual(merged["mix"]["receipt_sha256"], assembly.sha(base[0].parent / "mix.json"))
        self.assertFalse(list(out.rglob("unreferenced.txt")))
        self.assertEqual(assembly.sha(base[0]), base[1])
        with self.assertRaisesRegex(ValueError, "Output already exists"):
            staging.stage(self.plan, base, [extra], out)

    def test_rejects_wrong_pin_and_overlapping_shots(self):
        base = self.manifest("base", "base-clip")
        extra = self.manifest("extra", "base-clip")
        out = self.root / "staged"
        with self.assertRaisesRegex(ValueError, "Manifest digest mismatch"):
            staging.stage(self.plan, base, [(extra[0], "0" * 64)], out)
        with self.assertRaisesRegex(ValueError, "Duplicate shot IDs: base-clip"):
            staging.stage(self.plan, base, [extra], out)
        self.assertFalse(out.exists())

    def test_rejects_duplicate_json_keys_in_a_pinned_manifest(self):
        path = self.root / "duplicate.json"
        path.write_text('{"clips": {"base-clip": {}, "base-clip": {}}}', encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "Duplicate manifest key: base-clip"):
            staging.pinned_manifest(path, assembly.sha(path))

    def test_rejects_wrong_mix_clock_without_publishing(self):
        base = self.manifest("base", "base-clip", audio=True, mix_clock="0" * 64)
        extra = self.manifest("extra", "extra-clip")
        out = self.root / "staged"
        with self.assertRaisesRegex(ValueError, "Stereo mix receipt mismatch"):
            staging.stage(self.plan, base, [extra], out)
        self.assertFalse(out.exists())
        self.assertFalse(list(self.root.glob(".editorial-package-*")))


if __name__ == "__main__":
    unittest.main()

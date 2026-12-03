import json
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import blender_kit_export as kit
import produce
import studio
import vat
import vat_fixture


class KitRecipeTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name) / "recipe"
        self.root.mkdir()
        for name in ("base.glb", "mail.glb", "color.png", "roughness.png"):
            (self.root / name).write_bytes(name.encode())
        self.recipe = {
            "schema": 1, "recipe_type": "modular-kit", "id": "test-kit",
            "family": "roman-legionary", "status": "reviewed-compatible", "reviewer": "Test reviewer",
            "base": {"file": "base.glb", "sha256": self.sha("base.glb")},
            "wardrobe": [{
                "id": "mail-visual", "file": "mail.glb", "sha256": self.sha("mail.glb"),
                "rights": "Original candidate mesh, released under CC0-1.0",
                "evidence": {"tier": "attested", "source_ids": ["rost-2010-mail-and-dress"],
                             "note": "Attested fragments only; complete appearance is inferred."},
            }],
            "animation": {"clips": [{"name": "Walk", "action": "Walk"}]},
            "vat": {"atlas": {
                "albedo": "color.png", "albedo_sha256": self.sha("color.png"),
                "roughness": "roughness.png", "roughness_sha256": self.sha("roughness.png"),
            }},
        }

    def sha(self, name):
        return kit.digest(self.root / name)

    def validate(self, **kwargs):
        return kit.validate_recipe(self.recipe, self.root, **kwargs)

    def test_loads_pinned_maps_and_the_actual_episode_ledger(self):
        resolved = self.validate()
        self.assertEqual(resolved["vat"]["atlas"]["albedo_path"], self.root.resolve() / "color.png")
        self.assertEqual(set(resolved["evidence_ledger_sha256"]), set(kit.EVIDENCE_LEDGERS))

    def test_atlas_requires_both_hashes_even_for_dev(self):
        del self.recipe["vat"]["atlas"]["roughness_sha256"]
        with self.assertRaisesRegex(kit.KitError, "pinned lowercase sha256"):
            self.validate(dev=True)

    def test_atlas_rejects_mutation_and_escape(self):
        self.root.joinpath("color.png").write_bytes(b"changed")
        with self.assertRaisesRegex(kit.KitError, "sha256 mismatch"):
            self.validate()
        outside = self.root.parent / "other.png"
        outside.write_bytes(b"outside")
        self.recipe["vat"]["atlas"].update(albedo="../other.png", albedo_sha256=kit.digest(outside))
        with self.assertRaisesRegex(kit.KitError, "escapes the recipe directory"):
            self.validate()

    def test_attestation_requires_reviewed_reference_and_scoped_note(self):
        evidence = self.recipe["wardrobe"][0]["evidence"]
        evidence["source_ids"] = ["rost-wilbers-2010"]
        with self.assertRaisesRegex(kit.KitError, "reviewed item-level"):
            self.validate()
        evidence["source_ids"] = ["rost-2010-mail-and-dress"]
        evidence["note"] = ""
        with self.assertRaisesRegex(kit.KitError, "scope and limits"):
            self.validate()

    def test_rejects_unregistered_evidence_and_placeholder_rights(self):
        item = self.recipe["wardrobe"][0]
        item["evidence"]["source_ids"] = ["unregistered-claim"]
        with self.assertRaisesRegex(kit.KitError, "episode ledgers"):
            self.validate()
        item["evidence"]["source_ids"] = ["rost-2010-mail-and-dress"]
        item["rights"] = "PLACEHOLDER: document rights"
        with self.assertRaisesRegex(kit.KitError, "actual asset rights"):
            self.validate()


class KitVatTests(unittest.TestCase):
    @staticmethod
    def sample_receipt():
        return {"triangles": 4, "parts": [
            {"object": "Body", "triangles": 2, "moved_corners": 5},
            {"object": "Kit", "triangles": 2, "moved_corners": 5},
        ]}

    def test_far_and_distant_motion_requirements(self):
        receipt = self.sample_receipt()
        far = {"name": "LOD2", "tier": "far", "max_triangles": 1200}
        distant = {"name": "LOD3", "tier": "distant", "max_triangles": 160}
        kit.validate_budget_vat(far, receipt)
        receipt["parts"][0]["moved_corners"] = 3
        kit.validate_budget_vat(distant, receipt)
        with self.assertRaisesRegex(kit.KitError, "at least 5 moving VAT corners"):
            kit.validate_budget_vat(far, receipt)
        receipt["parts"][0]["moved_corners"] = 0
        with self.assertRaisesRegex(kit.KitError, "at least 3 moving VAT corners"):
            kit.validate_budget_vat(distant, receipt)
        del receipt["parts"][0]
        with self.assertRaisesRegex(kit.KitError, "two nonempty VAT parts"):
            kit.validate_budget_vat(distant, receipt)

    def test_bake_reseals_sampling_digest_after_attaching_maps(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            albedo = root / "color.png"
            roughness = root / "roughness.png"
            vat_fixture.write_fixture_png(albedo)
            vat_fixture.write_fixture_png(roughness, True)

            def export_parts(_parts, destination, *_args):
                vertices = [[x + offset, y, z] for offset in range(4)
                            for x, y, z in [(0, 0, 0), (1, 0, 0), (0, 1, 0)]]
                normals = [[0, 0, 1]] * 12
                peak = [[x, y, z + .1] for x, y, z in vertices]
                record = vat.bake({
                    "vertices": vertices, "normals": normals, "indices": list(range(12)),
                    "fps": 30, "uvs": [[0, 0], [1, 0], [0, 1]] * 4,
                    "frames": [{"positions": row, "normals": normals} for row in (vertices, peak, vertices)],
                }, destination)
                return {**self.sample_receipt(), "vat_sha256": kit.digest(destination / "vat.json"),
                        "unique_vertices": record["width"], "texture_bytes": record["texture_bytes"]}

            config = {"fps": 30, "atlas": {"albedo_path": albedo, "roughness_path": roughness,
                                          "albedo_sha256": kit.digest(albedo),
                                          "roughness_sha256": kit.digest(roughness)}}
            fake_bpy = SimpleNamespace(context=SimpleNamespace(scene=SimpleNamespace(frame_set=lambda _: None)))
            with patch.object(kit, "bpy", fake_bpy), patch.object(kit, "set_clip"), patch.object(kit, "clear_clip"):
                result, receipt = kit.bake_vat(
                    (SimpleNamespace(export_parts=export_parts), studio, produce),
                    root, {"name": "LOD2", "tier": "far", "max_triangles": 1200},
                    {"body": object(), "kit": object()}, SimpleNamespace(data=SimpleNamespace()),
                    {"frame_start": 1, "frame_end": 3}, config, None,
                )
            actual = json.loads((result / "blender-sampling.json").read_text())
            self.assertEqual(actual, receipt)
            self.assertEqual(actual["vat_sha256"], kit.digest(result / "vat.json"))
            self.assertEqual(vat.verify(result)["files"]["atlas-albedo.png"], kit.digest(albedo))


if __name__ == "__main__":
    unittest.main()

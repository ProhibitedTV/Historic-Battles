"""Headless Blender modular-kit exporter for Historic-Battles (Teutoburg starter kits).

Run inside Blender (4.1+; smoke-tested against the 5.x Python API) next to the repo's own tools:

  blender -b --python-exit-code 1 --python tools/blender_kit_export.py -- \
      --recipe kits/roman-legionary-a/recipe.json --out D:/Historic-Battles/art/kits/roman-legionary-a-v1 \
      [--repo-tools tools] [--no-vat] [--list-bones] [--validate-only] [--dev]

What it does (all outputs are candidates; nothing is approved automatically):
  1. Reads a pinned JSON kit recipe (schema 1, recipe_type "modular-kit").
  2. Normalises units (-> metres), up/forward (-> Blender Z-up, character faces -Y, i.e. glTF +Y-up/+Z-front;
     the same convention tools/blender_vat.py uses when it maps Blender (x,y,z) to Godot (x,z,-y)),
     and ground/centre (feet on Z=0, bounds centred on X/Y).
  3. Verifies one shared rest skeleton (names, parents, rest matrices) across every skinned input, the same
     exact-skeleton rule tools/blender_character_assemble.py and tools/blender_rig_reuse.py enforce.
  4. Builds sockets (empties parented to bones), attaches rigid props to sockets, and skins garments by
     transferring body weights (nearest-face interpolated), then limits to 4 influences and normalises.
  5. Exports LOD0 (and any further skeletal LOD) as self-contained rigged .glb with named animation clips,
     re-checked with the same logic as tools/art.py `check-glb`.
  6. Builds baked-vertex LODs and calls the repo's own tools/blender_vat.py export_parts, so the multipart
     VAT directory (vat.json, mesh.json, positions.rgba32f, normals.rgba32f, blender-sampling.json) is the
     exact format tools/neutral_crowd_fixture.py and engine/vat_asset.gd consume.
  7. Writes budget-assets.json (shaped for tools/character_budget.py `assets`) and kit-receipt.json.

KIT-CUSTOM marks details the repo does NOT define: recipe schema, socket names, material-slot budgets and
the optional stage-compat check. Everything else mirrors repo code.

Decimating skinned meshes is a technical candidate step only (tools/blender_refine.py says never to
decimate rigged characters for its own static pipeline); every receipt carries review_required.
"""
import argparse
import hashlib
import json
import math
import re
import struct
import sys
from pathlib import Path

try:  # Lets --validate-only and py_compile work outside Blender.
    import bpy
    from mathutils import Euler, Matrix, Vector
    from mathutils.bvhtree import BVHTree
    import bmesh
except ImportError:  # pragma: no cover
    bpy = None

SCHEMA = 1
RECIPE_TYPE = "modular-kit"  # KIT-CUSTOM
SLUG = re.compile(r"[a-z0-9][a-z0-9-]{0,70}\Z")  # tools/studio.py slug()
HEX64 = re.compile(r"[a-f0-9]{64}\Z")
EVIDENCE_TIERS = ("attested", "inferred", "speculative")
RESEARCH_PATH = Path("battles/rome/009-teutoburg-forest/research")
EVIDENCE_LEDGERS = ("equipment-evidence.json", "northern-material-culture.json")

# Mirrors tools/character_budget.py PROFILES (initial engineering thresholds, not approval).
TIER_PROFILES = {
    "full": {"max_triangles": 80000, "animation": "skeletal-full"},
    "middle": {"max_triangles": 12000, "animation": "skeletal-reduced"},
    "far": {"max_triangles": 1200, "animation": "baked-vertex"},
    "distant": {"max_triangles": 160, "animation": "baked-vertex"},
}
UNIT_FACTORS = {"metres": 1.0, "meters": 1.0, "decimetres": 0.1, "centimetres": 0.01, "millimetres": 0.001}
HEIGHT_ENVELOPE_M = (1.35, 2.15)  # review envelope from tools/blender_character_assemble.py

# KIT-CUSTOM socket table. Bone names assume the MakeHuman default skeleton behind the repo's 163-bone rig.
# The repo evidences only head, neck01, spine03, spine05, foot.L/R and upperarm*.L; the spine05=pelvis end of the chain is BELIEVED (MakeHuman default), not repo-evidenced; every other name is
# verified at runtime (use --list-bones) and can be remapped in recipe["sockets"].
def _sock(bone, anchor="bone_head"):
    return {"bone": bone, "anchor": anchor, "offset_m": [0, 0, 0], "rotation_deg": [0, 0, 0]}


DEFAULT_SOCKETS = {
    "SOCKET_head": _sock("head", "bone_center"),
    "SOCKET_hand_R": _sock("wrist.R"),
    "SOCKET_hand_L": _sock("wrist.L"),
    "SOCKET_forearm_L": _sock("lowerarm01.L", "bone_center"),
    "SOCKET_back": _sock("spine03", "bone_center"),
    "SOCKET_hip_R": _sock("spine05"),
    "SOCKET_hip_L": _sock("spine05"),
}
DEFAULT_MATERIAL_BUDGET = {"full": 12, "middle": 6, "far": 2, "distant": 1}  # KIT-CUSTOM proposal
DEFAULT_LODS = [
    {"name": "LOD0", "tier": "full", "ratio": 1.0, "max_triangles": 80000, "format": "glb"},
    {"name": "LOD1", "tier": "middle", "ratio": 0.15, "max_triangles": 12000, "format": "glb"},
    {"name": "LOD2", "tier": "far", "ratio": 0.02, "max_triangles": 1200, "format": "vat"},
    {"name": "LOD3", "tier": "distant", "ratio": 0.003, "max_triangles": 160, "format": "vat"},
]
REVIEW_REQUIRED = [
    "historical evidence tier of every part", "neck/collar seams", "garment-body penetration in motion",
    "weight-transfer deformation (shoulders, elbows, hips, knees)", "decimated LOD silhouette",
    "material response", "native Godot Forward+ close-up and motion review",
]


class KitError(ValueError):
    pass


def digest(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def write_json(path, obj):  # same atomic style as tools/produce.py write_json
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    tmp.replace(path)


# --------------------------------------------------------------------------------------------------
# Recipe validation (pure Python; runs without Blender)
# --------------------------------------------------------------------------------------------------
MISSING_FILES = []  # filled only when validating a schema-only draft (--validate-only --dev)
ALLOW_MISSING = False


def _resolve(recipe_dir, rel, dev, what, sha):
    if not isinstance(rel, str) or not rel or "\\" in rel or ":" in rel:
        raise KitError(f"{what}: invalid relative path {rel!r}")
    path = (recipe_dir / rel).resolve()
    if not path.is_relative_to(recipe_dir.resolve()):
        raise KitError(f"{what}: path escapes the recipe directory")
    if not path.is_file():
        if ALLOW_MISSING:
            MISSING_FILES.append(rel)
            return path
        raise KitError(f"{what}: missing file {path}")
    pinned = isinstance(sha, str) and HEX64.fullmatch(sha) is not None
    if not pinned and not dev:
        raise KitError(f"{what}: pinned lowercase sha256 required for {rel}")
    if pinned and digest(path) != sha:
        raise KitError(f"{what}: sha256 mismatch for {rel}")
    return path


def load_evidence(ledger_root):
    sources, reviewed, pins = set(), set(), {}
    for name in EVIDENCE_LEDGERS:
        path = ledger_root / name
        data = path.read_bytes()
        ledger = json.loads(data)
        if ledger.get("episode") != "009-teutoburg-forest":
            raise KitError(f"{name}: expected Teutoburg evidence ledger")
        pins[name] = hashlib.sha256(data).hexdigest()
        sources.update(row["id"] for row in ledger["sources"]
                       if not any(tag in row.get("tier", "") for tag in ("discovery", "-lead")))
        reviewed.update(row["id"] for row in ledger.get("reviewed_visual_references", [])
                        if row["state"] == "reference-reviewed")
    return sources, reviewed, pins


def validate_evidence(item, label, sources, reviewed, dev):
    rights = item.get("rights")
    if not isinstance(rights, str) or not rights.strip():
        raise KitError(f"{label}: rights statement required")
    placeholder = rights.strip().casefold()
    if not dev and (placeholder.startswith("placeholder") or placeholder in {"unknown", "tbd", "todo"}):
        raise KitError(f"{label}: record the actual asset rights and origin")

    evidence = item.get("evidence")
    if not isinstance(evidence, dict) or evidence.get("tier") not in EVIDENCE_TIERS:
        raise KitError(f"{label}: evidence.tier must be one of {EVIDENCE_TIERS}")
    tier = evidence["tier"]
    refs = evidence.get("source_ids")
    if not isinstance(refs, list) or any(not isinstance(ref, str) or not ref for ref in refs):
        raise KitError(f"{label}: evidence.source_ids must contain source ID strings")
    if set(refs) - (sources | reviewed):
        raise KitError(f"{label}: source IDs must refer to evidence in the episode ledgers")
    if (tier == "attested" or (tier == "inferred" and not dev)) and not refs:
        raise KitError(f"{label}: {tier} evidence requires a source reference")
    if tier == "attested" and not dev:
        if not reviewed.intersection(refs):
            raise KitError(f"{label}: attested evidence requires a reviewed item-level reference")
        note = evidence.get("note")
        if not isinstance(note, str) or not note.strip():
            raise KitError(f"{label}: document the scope and limits of the attestation")


def validate_recipe(recipe, recipe_dir, dev=False, *, ledger_root=None):
    """Return a normalised copy with resolved paths. Raises KitError with a precise message."""
    r = json.loads(json.dumps(recipe))
    if r.get("schema") != SCHEMA or r.get("recipe_type") != RECIPE_TYPE:
        raise KitError(f"Expected schema {SCHEMA} and recipe_type {RECIPE_TYPE!r}")
    if not isinstance(r.get("id"), str) or not SLUG.fullmatch(r["id"]):
        raise KitError("id must match [a-z0-9][a-z0-9-]{0,70} (it prefixes character_budget asset ids)")
    if not str(r.get("family", "")).strip():
        raise KitError("family required (e.g. roman-legionary, germanic)")
    if r.get("status") not in ("candidate-unreviewed", "reviewed-compatible"):
        raise KitError("status must be candidate-unreviewed or reviewed-compatible")
    if r["status"] == "reviewed-compatible" and not str(r.get("reviewer", "")).strip():
        raise KitError("reviewed-compatible recipes need a reviewer")
    if r["status"] != "reviewed-compatible" and not dev:
        raise KitError("Reviewed recipe required (or pass --dev for an explicitly unreviewed technical run)")

    if r.get("wardrobe") or r.get("gear"):
        ledger_root = ledger_root or Path(__file__).resolve().parent.parent / RESEARCH_PATH
        known_sources, reviewed_refs, pins = load_evidence(ledger_root)
        r["evidence_ledger_sha256"] = pins
    else:
        known_sources, reviewed_refs = set(), set()
        r["evidence_ledger_sha256"] = {}

    units = r.setdefault("units", {})
    units.setdefault("source_units", "metres")
    if units["source_units"] not in UNIT_FACTORS:
        raise KitError("units.source_units must be one of " + ", ".join(UNIT_FACTORS))
    units.setdefault("fit_height_m", None)
    units.setdefault("height_envelope_m", list(HEIGHT_ENVELOPE_M))
    orient = r.setdefault("orientation", {})
    orient.setdefault("source_up", "Z")
    orient.setdefault("source_forward", "-Y")
    if orient["source_up"] not in ("Z", "Y") or orient["source_forward"] not in ("-Y", "+Y", "-X", "+X"):
        raise KitError("orientation: source_up Z|Y; source_forward -Y|+Y|-X|+X (expressed after the up-axis fix)")

    base = r.get("base")
    if not isinstance(base, dict):
        raise KitError("base required")
    base["path"] = _resolve(recipe_dir, base.get("file"), dev, "base", base.get("sha256"))
    base.setdefault("armature", None)
    base.setdefault("body_mesh", None)
    base.setdefault("expected_bones", None)
    base.setdefault("required_bones", [])

    sockets = {k: dict(v) for k, v in DEFAULT_SOCKETS.items()}
    for name, spec in (r.get("sockets") or {}).items():
        if not name.startswith("SOCKET_"):
            raise KitError("socket names must start with SOCKET_: " + name)
        merged = sockets.get(name, _sock(spec.get("bone", "")))
        merged.update(spec)
        if not merged.get("bone"):
            raise KitError("socket needs a bone: " + name)
        sockets[name] = merged
    for name, s in sockets.items():
        if s["anchor"] not in ("bone_head", "bone_tail", "bone_center") or len(s["offset_m"]) != 3 or len(s["rotation_deg"]) != 3:
            raise KitError("invalid socket spec: " + name)
    r["sockets"] = sockets

    seen = {"body"}
    for group, default_mode in (("wardrobe", "transfer"), ("gear", "rigid")):
        for item in r.setdefault(group, []):
            ident = item.get("id")
            if not isinstance(ident, str) or not SLUG.fullmatch(ident) or ident in seen:
                raise KitError(f"{group}: invalid or duplicate id {ident!r}")
            seen.add(ident)
            validate_evidence(item, f"{group}/{ident}", known_sources, reviewed_refs, dev)
            item["path"] = _resolve(recipe_dir, item.get("file"), dev, f"{group}/{ident}", item.get("sha256"))
            item.setdefault("mode", default_mode)
            if group == "wardrobe" and item["mode"] not in ("transfer", "prebound"):
                raise KitError(f"wardrobe/{ident}: mode must be transfer|prebound")
            if group == "gear":
                if item["mode"] not in ("rigid", "transfer"):
                    raise KitError(f"gear/{ident}: mode must be rigid|transfer")
                if item["mode"] == "rigid" and item.get("socket") not in sockets:
                    raise KitError(f"gear/{ident}: socket must be one of {sorted(sockets)}")
            item.setdefault("offset_m", [0, 0, 0])
            item.setdefault("rotation_deg", [0, 0, 0])
            item.setdefault("vat_part", "kit")
            item.setdefault("smooth_iterations", 2)
            item.setdefault("already_registered", False)
            if item["vat_part"] not in ("body", "kit"):
                raise KitError(f"{group}/{ident}: vat_part must be body|kit")

    lods = r.get("lods") or [dict(x) for x in DEFAULT_LODS]
    names = set()
    for lod in lods:
        if not re.fullmatch(r"LOD[0-9]", lod.get("name", "")) or lod["name"] in names:
            raise KitError("lods: unique names LOD0..LOD9")
        names.add(lod["name"])
        if lod.get("tier") not in TIER_PROFILES:
            raise KitError(f"{lod['name']}: tier must be one of {sorted(TIER_PROFILES)}")
        profile = TIER_PROFILES[lod["tier"]]
        lod.setdefault("max_triangles", profile["max_triangles"])
        lod.setdefault("ratio", 1.0)
        lod.setdefault("format", "vat" if profile["animation"] == "baked-vertex" else "glb")
        if not 1 <= lod["max_triangles"] <= profile["max_triangles"]:
            raise KitError(f"{lod['name']}: max_triangles must be 1..{profile['max_triangles']} for tier {lod['tier']}")
        if not 0 < lod["ratio"] <= 1:
            raise KitError(f"{lod['name']}: ratio must be in (0,1]")
        want = "vat" if profile["animation"] == "baked-vertex" else "glb"
        if lod["format"] != want:
            raise KitError(f"{lod['name']}: tier {lod['tier']} ({profile['animation']}) requires format {want}")
        lod.setdefault("material_budget", DEFAULT_MATERIAL_BUDGET[lod["tier"]])
        lod.setdefault("delimit", ["MATERIAL", "UV"])
    if not any(l["tier"] == "full" for l in lods):
        raise KitError("a full-tier LOD (LOD0) is required")
    r["lods"] = lods

    anim = r.setdefault("animation", {})
    anim.setdefault("fps", 30)
    clips = anim.setdefault("clips", [])
    if not clips or len({c.get("name") for c in clips}) != len(clips):
        raise KitError("animation.clips: at least one uniquely named clip required")
    for c in clips:
        if not str(c.get("name", "")).strip() or not str(c.get("action", "")).strip():
            raise KitError("each clip needs name (exported name) and action (Blender action name)")
    if anim.get("donor"):
        d = anim["donor"]
        d["path"] = _resolve(recipe_dir, d.get("file"), dev, "animation.donor", d.get("sha256"))
    vat = r.setdefault("vat", {})
    vat.setdefault("clip", clips[0]["name"])
    vat.setdefault("fps", 30)
    if vat["clip"] not in {c["name"] for c in clips}:
        raise KitError("vat.clip must name one of animation.clips")
    if any(l["format"] == "vat" for l in lods):
        # blender_vat.export_parts: 2 <= end-start <= 240 and fps 1..60; the clip must be loop-closed (vat.bake).
        # start/end default to the clip's own frame range (checked again at run time).
        if not 1 <= vat["fps"] <= 60 or any(k in vat and not isinstance(vat[k], int) for k in ("start", "end")):
            raise KitError("vat.fps must be 1..60 and vat.start/vat.end (optional) integers")
    if "atlas" in vat:
        atlas = vat["atlas"]
        if not isinstance(atlas, dict):
            raise KitError("vat.atlas must specify two maps and their hashes")
        for kind in ("albedo", "roughness"):
            sha = atlas.get(f"{kind}_sha256")
            if not isinstance(sha, str) or not HEX64.fullmatch(sha):
                raise KitError(f"vat.atlas.{kind}: pinned lowercase sha256 required")
            path = _resolve(recipe_dir, atlas.get(kind), False, f"vat.atlas.{kind}", sha)
            if not path.is_file():
                raise KitError(f"vat.atlas.{kind}: map file required")
            atlas[f"{kind}_path"] = path

    sc = r.setdefault("stage_compat", {"enabled": False})
    if sc.get("enabled"):
        if not any("NeutralArmStudy" in c["name"] for c in clips):
            raise KitError("stage_compat: engine/character_study.gd plays the clip whose name contains 'NeutralArmStudy'; add one to animation.clips")
        sc["cloth_texture_path"] = _resolve(recipe_dir, sc.get("cloth_texture"), dev, "stage_compat.cloth_texture", sc.get("cloth_texture_sha256"))
        sc.setdefault("cloth_material", "Woven cloth engineering study (kit " + r["id"] + ")")
    r["materials"] = r.get("materials") or {}
    return r


# --------------------------------------------------------------------------------------------------
# GLB helpers (pure Python; mirror tools/art.py glb() and tools/performance_glb.py)
# --------------------------------------------------------------------------------------------------
def read_glb(path):
    raw = Path(path).read_bytes()
    if len(raw) < 20:
        raise KitError("Truncated GLB")
    magic, version, length = struct.unpack_from("<4sII", raw)
    if (magic, version, length) != (b"glTF", 2, len(raw)):
        raise KitError("Bad GLB header")
    offset, chunks = 12, []
    while offset < len(raw):
        if offset + 8 > len(raw):
            raise KitError("Truncated chunk")
        n, kind = struct.unpack_from("<I4s", raw, offset)
        offset += 8
        if n % 4 or offset + n > len(raw):
            raise KitError("Invalid chunk length")
        chunks.append((kind, raw[offset:offset + n]))
        offset += n
    if not chunks or chunks[0][0] != b"JSON":
        raise KitError("Missing JSON chunk")
    return json.loads(chunks[0][1]), chunks


def art_check_glb(path):
    """Same acceptance logic as tools/art.py glb() (the `check-glb` action)."""
    doc, chunks = read_glb(path)
    if doc.get("asset", {}).get("version") != "2.0" or not doc.get("meshes") or not doc.get("scenes"):
        raise KitError("Missing GLTF scene/mesh")
    for item in doc.get("buffers", []) + doc.get("images", []):
        if "uri" in item:
            raise KitError("Require self-contained GLB")
    if len(chunks) < 2 or chunks[1][0] != b"BIN\x00":
        raise KitError("Missing embedded geometry")
    return {"meshes": len(doc["meshes"]), "materials": len(doc.get("materials", [])),
            "skins": len(doc.get("skins", [])), "animations": len(doc.get("animations", []))}


def rename_glb_animations(path, names_in_order):
    """Rewrite only animation names in the JSON chunk; binary payload untouched (tools/performance_glb.py technique)."""
    raw = Path(path).read_bytes()
    doc, _ = read_glb(path)
    anims = doc.get("animations", [])
    if len(anims) != len(names_in_order):
        return False
    changed = False
    for a, new in zip(anims, names_in_order):
        if a.get("name") != new:
            a["name"] = new
            changed = True
    if not changed:
        return False
    n = struct.unpack_from("<I", raw, 12)[0]
    tail = raw[20 + n:]
    encoded = json.dumps(doc, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    encoded += b" " * (-len(encoded) % 4)
    out = struct.pack("<4sII", b"glTF", 2, 20 + len(encoded) + len(tail)) + struct.pack("<I4s", len(encoded), b"JSON") + encoded + tail
    tmp = Path(path).with_suffix(".tmp")
    tmp.write_bytes(out)
    tmp.replace(path)
    return True


def stage_compat_report(path):
    """KIT-CUSTOM check of what tools/stage_character.py split(), neutral_crowd_fixture.verify_foreground and
    engine/character_study.gd require of a foreground GLB."""
    doc, _ = read_glb(path)
    problems = []
    cloth = [m["name"] for m in doc.get("materials", []) if "Woven cloth engineering study" in m.get("name", "")]
    if len(cloth) != 1:
        problems.append(f"expected exactly one material containing 'Woven cloth engineering study', found {len(cloth)}")
    if len(doc.get("images", [])) != 1 or len(doc.get("textures", [])) != 1:
        problems.append("stage_character.split() requires exactly 1 embedded image/texture (the cloth PNG) when no eye texture is used")
    if len(doc.get("skins", [])) < 1 or len(doc.get("animations", [])) < 1 or len(doc.get("meshes", [])) < 2:
        problems.append("verify_foreground needs skins>=1, animations>=1, meshes>=2")
    names = [a.get("name", "") for a in doc.get("animations", [])]
    if not any("NeutralArmStudy" in n for n in names):
        problems.append("no exported animation name contains 'NeutralArmStudy'")
    return {"ok": not problems, "problems": problems, "cloth_material": cloth, "animations": names}


# --------------------------------------------------------------------------------------------------
# Blender-side helpers
# --------------------------------------------------------------------------------------------------
def need_bpy():
    if bpy is None:
        raise KitError("This step must run inside Blender (blender -b --python ... -- ...)")


def select_only(objects, active=None):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objects:
        o.select_set(True)
    bpy.context.view_layer.objects.active = active or (objects[0] if objects else None)


def import_file(path):
    """Import .glb/.gltf/.blend; return new MESH/ARMATURE/EMPTY objects (mesh data made single-user)."""
    before = set(bpy.data.objects)
    ext = Path(path).suffix.lower()
    if ext in (".glb", ".gltf"):
        bpy.ops.import_scene.gltf(filepath=str(path))
    elif ext == ".blend":
        with bpy.data.libraries.load(str(path), link=False) as (src, dst):
            dst.objects = list(src.objects)
            dst.actions = list(src.actions)
        for o in dst.objects:
            if o is not None and o.name not in bpy.context.scene.objects:
                bpy.context.scene.collection.objects.link(o)
    else:
        raise KitError("Expected .glb, .gltf or .blend: " + str(path))
    new = [o for o in bpy.data.objects if o not in before and o.type in ("MESH", "ARMATURE", "EMPTY")]
    for o in new:
        if o.type == "MESH" and o.data.users > 1:
            o.data = o.data.copy()
    return new


def iter_fcurves(action):
    """Legacy (<=4.3) and layered (>=4.4) action storage."""
    if hasattr(action, "fcurves") and len(action.fcurves):
        yield from action.fcurves
        return
    for layer in getattr(action, "layers", []):
        for strip in layer.strips:
            for bag in getattr(strip, "channelbags", []):
                yield from bag.fcurves


def scale_action_translations(action, factor):
    """transform_apply does not rescale bone translation keys; do it explicitly when units change."""
    for fc in iter_fcurves(action):
        if fc.data_path.endswith(".location"):
            for kp in fc.keyframe_points:
                kp.co[1] *= factor
                kp.handle_left[1] *= factor
                kp.handle_right[1] *= factor
            fc.update()


def mesh_objects(objs):
    return [o for o in objs if o.type == "MESH"]


def rest_bounds(meshes):
    pts = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
    if not pts:
        raise KitError("No geometry to measure")
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    return lo, hi


def _apply_all(objs):
    select_only(objs, next((o for o in objs if o.type == "ARMATURE"), objs[0]))
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True, properties=False)


def normalise_group(objs, units, orientation, actions=()):
    """Scale to metres and fix up/forward so the character faces Blender -Y (glTF +Z front); apply transforms."""
    factor = UNIT_FACTORS[units["source_units"]]
    up_fix = Matrix.Rotation(math.radians(90), 4, "X") if orientation["source_up"] == "Y" else Matrix.Identity(4)
    fx, fy = {"-Y": (0, -1), "+Y": (0, 1), "-X": (-1, 0), "+X": (1, 0)}[orientation["source_forward"]]
    turn = Matrix.Rotation(math.atan2(-1, 0) - math.atan2(fy, fx), 4, "Z")
    m = turn @ up_fix @ Matrix.Scale(factor, 4)
    for o in [x for x in objs if x.parent not in objs]:
        o.matrix_world = m @ o.matrix_world
    bpy.context.view_layer.update()
    _apply_all(objs)
    if factor != 1.0:
        for a in actions:
            scale_action_translations(a, factor)
    return m


def place_on_ground(objs, meshes, fit_height=None):
    """Feet on Z=0 and bounds centred on X/Y (optionally fit height). Returns the world matrix applied."""
    bpy.context.view_layer.update()
    lo, hi = rest_bounds(meshes)
    s = float(fit_height) / (hi.z - lo.z) if fit_height else 1.0
    centre = Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z))
    t = Matrix.Scale(s, 4) @ Matrix.Translation(-centre)
    apply_world(objs, t)
    return t


def apply_world(objs, matrix):
    for o in [x for x in objs if x.parent not in objs]:
        o.matrix_world = matrix @ o.matrix_world
    bpy.context.view_layer.update()
    _apply_all(objs)
    bpy.context.view_layer.update()


def rig_signature(arm):
    return {b.name: (b.parent.name if b.parent else None, tuple(round(v, 5) + 0.0 for row in b.matrix_local for v in row))
            for b in arm.data.bones}


def signature_digest(sig):
    blob = json.dumps(sorted((k, v[0], list(v[1])) for k, v in sig.items()), separators=(",", ":")).encode()
    return hashlib.sha256(blob).hexdigest()


def find_base(objs, spec):
    arms = [o for o in objs if o.type == "ARMATURE"]
    if spec.get("armature"):
        arms = [o for o in arms if o.name == spec["armature"]]
    if len(arms) != 1:
        raise KitError(f"Expected exactly one base armature, found {[a.name for a in arms]}")
    arm = arms[0]
    skinned = [o for o in mesh_objects(objs) if any(m.type == "ARMATURE" and m.object == arm for m in o.modifiers)]
    if not skinned:
        raise KitError("Base has no skinned mesh")
    if spec.get("body_mesh"):
        body = next((o for o in skinned if o.name == spec["body_mesh"]), None)
        if body is None:
            raise KitError("base.body_mesh not found among skinned meshes: " + str([o.name for o in skinned]))
    else:
        body = max(skinned, key=lambda o: len(o.data.vertices))
    return arm, body, skinned


def check_weights(mesh, arm, label):
    """Mirror blender_character_assemble.inspect(): all vertices deformed, weights sum ~1; plus <=4 influences."""
    bones = set(arm.data.bones.keys())
    worst, max_inf = 1.0, 0
    for v in mesh.data.vertices:
        w = [g.weight for g in v.groups if mesh.vertex_groups[g.group].name in bones and g.weight > 0]
        if not w:
            raise KitError(f"{label}: unweighted vertex {v.index}")
        total = sum(w)
        if abs(total - 1) > 0.02:
            raise KitError(f"{label}: weights sum {total:.3f} at vertex {v.index}")
        worst = min(worst, total)
        max_inf = max(max_inf, len(w))
    if max_inf > 4:
        raise KitError(f"{label}: {max_inf} influences (glTF JOINTS_0 carries 4)")
    return {"vertices": len(mesh.data.vertices), "max_influences": max_inf, "min_weight_sum": round(worst, 4)}


def add_armature_modifier(obj, arm):
    for m in [m for m in obj.modifiers if m.type == "ARMATURE"]:
        obj.modifiers.remove(m)
    mod = obj.modifiers.new("Skin", "ARMATURE")
    mod.object = arm
    mod.use_vertex_groups = True
    return mod


def parent_to_armature(obj, arm):
    mw = obj.matrix_world.copy()
    obj.parent = arm
    obj.parent_type = "OBJECT"
    obj.matrix_parent_inverse = arm.matrix_world.inverted()
    obj.matrix_world = mw


def limit_and_normalise(obj, limit=4):
    """Requires the Armature modifier already on obj so BONE_DEFORM groups resolve."""
    select_only([obj], obj)
    for op, kwargs in ((bpy.ops.object.vertex_group_limit_total, {"limit": limit}),
                       (bpy.ops.object.vertex_group_normalize_all, {"lock_active": False})):
        try:
            op(group_select_mode="BONE_DEFORM", **kwargs)
        except RuntimeError:
            op(group_select_mode="ALL", **kwargs)


def transfer_weights(target, body, arm, smooth_iterations=2):
    """Skin a static garment: copy body weights by nearest-face interpolation (rest pose), then clean up."""
    prior = arm.data.pose_position
    arm.data.pose_position = "REST"
    bpy.context.view_layer.update()
    for m in [m for m in target.modifiers if m.type == "ARMATURE"]:
        target.modifiers.remove(m)
    target.vertex_groups.clear()
    deform = [g.name for g in body.vertex_groups if g.name in arm.data.bones and arm.data.bones[g.name].use_deform]
    if not deform:
        raise KitError("Base body has no deform vertex groups to transfer")
    for name in deform:
        target.vertex_groups.new(name=name)
    mod = target.modifiers.new("KitWeightTransfer", "DATA_TRANSFER")
    mod.object = body
    mod.use_object_transform = True
    mod.use_vert_data = True
    mod.data_types_verts = {"VGROUP_WEIGHTS"}
    mod.vert_mapping = "POLYINTERP_NEAREST"
    mod.layers_vgroup_select_src = "ALL"
    mod.layers_vgroup_select_dst = "NAME"
    mod.mix_mode = "REPLACE"
    mod.mix_factor = 1.0
    select_only([target], target)
    bpy.ops.object.modifier_apply(modifier=mod.name)
    add_armature_modifier(target, arm)
    parent_to_armature(target, arm)
    if smooth_iterations:
        try:  # optional cleanup; some builds refuse the operator outside weight-paint mode
            select_only([target], target)
            bpy.ops.object.vertex_group_smooth(group_select_mode="BONE_DEFORM", factor=0.5, repeat=int(smooth_iterations), expand=0.0)
        except RuntimeError:
            pass
    limit_and_normalise(target)
    arm.data.pose_position = prior
    bpy.context.view_layer.update()


def skin_rigid_to_bone(obj, arm, bone_name):
    """Bake a rigid prop into armature space with 100% weight on one bone (LOD merging and VAT)."""
    me = obj.data
    me.transform(obj.matrix_world)
    obj.parent = None
    obj.matrix_basis = Matrix.Identity(4)
    obj.vertex_groups.clear()
    vg = obj.vertex_groups.new(name=bone_name)
    vg.add(list(range(len(me.vertices))), 1.0, "REPLACE")
    add_armature_modifier(obj, arm)
    parent_to_armature(obj, arm)


def make_sockets(arm, sockets):
    """Empties parented to bones. Unresolvable bones give None (reported; fatal only if a gear piece needs it)."""
    made = {}
    bpy.context.view_layer.update()
    for name, spec in sockets.items():
        bone = arm.data.bones.get(spec["bone"])
        if bone is None:
            made[name] = None
            continue
        anchor = {"bone_head": Vector((0, 0, 0)), "bone_tail": Vector((0, bone.length, 0)),
                  "bone_center": Vector((0, bone.length / 2, 0))}[spec["anchor"]]
        off = Matrix.Translation(Vector(spec["offset_m"])) @ Euler([math.radians(a) for a in spec["rotation_deg"]]).to_matrix().to_4x4()
        world = arm.matrix_world @ bone.matrix_local @ Matrix.Translation(anchor) @ off
        e = bpy.data.objects.new(name, None)
        e.empty_display_type = "ARROWS"
        e.empty_display_size = 0.05
        bpy.context.scene.collection.objects.link(e)
        e.parent = arm
        e.parent_type = "BONE"
        e.parent_bone = bone.name
        e.matrix_parent_inverse = Matrix.Identity(4)
        bpy.context.view_layer.update()
        e.matrix_world = world
        e["kit_socket"] = name
        made[name] = e
    return made


def attach_rigid(obj, socket, offset_m, rotation_deg):
    obj.parent = socket
    obj.parent_type = "OBJECT"
    obj.matrix_parent_inverse = Matrix.Identity(4)
    obj.matrix_basis = Matrix.Translation(Vector(offset_m)) @ Euler([math.radians(a) for a in rotation_deg]).to_matrix().to_4x4()


def bone_coverage(objs):
    """Bones that dominate at least one rendered triangle vertex; a crude guard against decimation deleting limbs/props."""
    seen = set()
    for o in mesh_objects(objs):
        me = o.data
        me.calc_loop_triangles()
        for t in me.loop_triangles:
            for vi in t.vertices:
                groups = me.vertices[vi].groups
                if groups:
                    best = max(groups, key=lambda g: g.weight)
                    if best.weight > 0.5:
                        seen.add(o.vertex_groups[best.group].name)
    return seen


def tri_count(obj):
    obj.data.calc_loop_triangles()
    return len(obj.data.loop_triangles)


def apply_non_armature_modifiers(obj):
    select_only([obj], obj)
    for mod in [m for m in obj.modifiers if m.type != "ARMATURE"]:
        bpy.ops.object.modifier_apply(modifier=mod.name)


def principled(mat):
    if not mat.use_nodes:
        mat.use_nodes = True
    node = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if node is None:
        raise KitError("Material without Principled BSDF: " + mat.name)
    return node


def merge_duplicate_materials(objs):
    """Importing several files yields 'Name.001' clones; fold clones into the original when the PBR factors match and no textures are linked."""
    def key(mat):
        b = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None) if mat.use_nodes else None
        if b is None or any(i.is_linked for i in (b.inputs["Base Color"], b.inputs["Roughness"], b.inputs["Metallic"])):
            return None
        return (tuple(round(x, 4) for x in b.inputs["Base Color"].default_value), round(b.inputs["Roughness"].default_value, 4), round(b.inputs["Metallic"].default_value, 4))
    merged = {}
    for o in mesh_objects(objs):
        for slot in o.material_slots:
            m = slot.material
            match = re.fullmatch(r"(.*)\.\d{3}", m.name) if m else None
            if match and match.group(1) in bpy.data.materials:
                original = bpy.data.materials[match.group(1)]
                if key(m) is not None and key(m) == key(original):
                    slot.material = original
                    merged[m.name] = original.name
    return merged


def style_materials(recipe, objs):
    """Apply recipe material specs; mirror Principled base colour into diffuse_color (the VAT exporter reads that)."""
    used = {s.material for o in mesh_objects(objs) for s in o.material_slots if s.material}
    for mat in used:
        spec = recipe["materials"].get(mat.name)
        if spec:
            bsdf = principled(mat)
            if "base_color_linear" in spec and not bsdf.inputs["Base Color"].is_linked:
                bsdf.inputs["Base Color"].default_value = spec["base_color_linear"]
            for key, sock in (("roughness", "Roughness"), ("metallic", "Metallic")):
                if key in spec and not bsdf.inputs[sock].is_linked:
                    bsdf.inputs[sock].default_value = spec[key]
        if mat.use_nodes:
            bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
            if bsdf is not None and not bsdf.inputs["Base Color"].is_linked:
                mat.diffuse_color = tuple(bsdf.inputs["Base Color"].default_value)
    return sorted(m.name for m in used)


def apply_stage_compat(recipe, objs):
    """KIT-CUSTOM: one cloth material carrying the embedded cloth PNG; stage_character.split() replaces it with cloth.png."""
    sc = recipe["stage_compat"]
    name = sc["cloth_material"]
    mat = bpy.data.materials.get(name)
    if mat is None or not any(s.material == mat for o in mesh_objects(objs) for s in o.material_slots):
        raise KitError(f"stage_compat: no mesh uses a material named {name!r}; set wardrobe[].material to it")
    bsdf = principled(mat)
    img = bpy.data.images.load(str(sc["cloth_texture_path"]), check_existing=True)
    tex = mat.node_tree.nodes.new("ShaderNodeTexImage")
    tex.image = img
    mat.node_tree.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])


def count_materials(objs):
    return len({s.material.name for o in mesh_objects(objs) for s in o.material_slots if s.material})


def resident_bytes_estimate(objs):
    """Engineering estimate only: pos/normal/uv/tangent/joints/weights per vertex, 32-bit indices, RGBA8 mip chain."""
    meshes = mesh_objects(objs)
    verts = sum(len(o.data.vertices) for o in meshes)
    tris = sum(tri_count(o) for o in meshes)
    seen, tex = set(), 0
    for o in meshes:
        for s in o.material_slots:
            if s.material and s.material.use_nodes:
                for n in s.material.node_tree.nodes:
                    if n.type == "TEX_IMAGE" and n.image and n.image.name not in seen:
                        seen.add(n.image.name)
                        tex += int(n.image.size[0] * n.image.size[1] * 4 * 4 / 3)
    return int(verts * (12 + 12 + 8 + 16 + 8 + 16) + tris * 12 + tex)


# --------------------------------------------------------------------------------------------------
# Animation, fit check, LODs, export
# --------------------------------------------------------------------------------------------------
def import_with_actions(path):
    before = set(bpy.data.actions)
    objs = import_file(path)
    return objs, [a for a in bpy.data.actions if a not in before]


def import_donor_actions(arm, donor, units, orientation, ground_t):
    """Exact rest-skeleton reuse (tools/blender_rig_reuse.py rule): reject any mismatch, never retarget."""
    if abs(ground_t.to_scale().x - 1.0) > 1e-6:
        raise KitError("animation.donor cannot be combined with units.fit_height_m scaling")
    objs, actions = import_with_actions(donor["path"])
    donor_arms = [o for o in objs if o.type == "ARMATURE"]
    if len(donor_arms) != 1:
        raise KitError("Donor must contain exactly one armature")
    normalise_group(objs, units, orientation, actions)
    apply_world(objs, ground_t)
    if rig_signature(donor_arms[0]) != rig_signature(arm):
        raise KitError("Donor rest skeleton/hierarchy differs from the base: author a retarget separately")
    for a in actions:
        a.use_fake_user = True
    for o in objs:
        bpy.data.objects.remove(o, do_unlink=True)
    return actions


def collect_clips(arm, recipe):
    """Resolve recipe clips to actions, rename to the exported name, and give each its own NLA track."""
    fps = recipe["animation"]["fps"]
    bpy.context.scene.render.fps = fps
    bpy.context.scene.render.fps_base = 1.0
    pool = list(bpy.data.actions)
    ad = arm.animation_data_create()
    ad.action = None
    for t in list(ad.nla_tracks):
        ad.nla_tracks.remove(t)
    resolved = []
    for clip in recipe["animation"]["clips"]:
        matches = [a for a in pool if a.name == clip["action"]] or [a for a in pool if a.name.startswith(clip["action"] + ".")]
        if len(matches) != 1:
            raise KitError(f"Missing or ambiguous action {clip['action']!r} for clip {clip['name']!r}; available: {sorted(a.name for a in pool)}")
        action = matches[0]
        action.use_fake_user = True
        start, end = action.frame_range
        resolved.append({"name": clip["name"], "frame_start": math.floor(start + 1e-6), "frame_end": math.ceil(end - 1e-6), "fps": fps, "action": action})
    for c in resolved:
        c["action"].name = c["name"]
        track = ad.nla_tracks.new()
        track.name = c["name"]
        strip = track.strips.new(c["name"], c["frame_start"], c["action"])
        strip.name = c["name"]
    return resolved


def set_clip(arm, clip):
    """Evaluate exactly one clip (mute NLA, assign action) for VAT sampling and fit checks."""
    ad = arm.animation_data
    for t in ad.nla_tracks:
        t.mute = True
    ad.action = clip["action"]
    bpy.context.scene.frame_start = clip["frame_start"]
    bpy.context.scene.frame_end = clip["frame_end"]


def clear_clip(arm):
    ad = arm.animation_data
    ad.action = None
    for t in ad.nla_tracks:
        t.mute = False


def fit_report(arm, body, garments, clip, samples=5):
    """KIT-CUSTOM: body-vs-garment triangle overlap counts at rest-start and sampled frames of one clip."""
    set_clip(arm, clip)
    f0, f1 = clip["frame_start"], clip["frame_end"]
    frames = sorted({f0 + round((f1 - f0) * i / max(1, samples - 1)) for i in range(samples)})
    rows = []
    for f in frames:
        bpy.context.scene.frame_set(f)
        bpy.context.view_layer.update()
        deps = bpy.context.evaluated_depsgraph_get()
        counts = {}
        for g in garments:
            counts[g.name] = len(BVHTree.FromObject(body, deps).overlap(BVHTree.FromObject(g, deps)))
        rows.append({"frame": f, "body_garment_overlaps": counts})
    bpy.context.scene.frame_set(f0)
    clear_clip(arm)
    return {"clip": clip["name"], "samples": rows, "garments": [g.name for g in garments],
            "zero_overlap": all(v == 0 for r in rows for v in r["body_garment_overlaps"].values())}


def duplicate_for_lod(obj, suffix):
    d = obj.copy()
    d.data = obj.data.copy()
    d.name = f"{obj.name}_{suffix}"
    d.data.name = d.name
    bpy.context.scene.collection.objects.link(d)
    return d


def merge_objects(objs, name):
    if len(objs) > 1:
        select_only(objs, objs[0])
        bpy.ops.object.join()
        out = bpy.context.view_layer.objects.active
    else:
        out = objs[0]
    out.name = name
    out.data.name = name
    return out


def decimate_to(obj, ratio, delimit):
    if ratio >= 0.9999:
        return
    if obj.data.shape_keys:
        select_only([obj], obj)
        obj.shape_key_clear()  # LODs bake the basis shape (recorded as a review item)
    mod = obj.modifiers.new("KitLOD", "DECIMATE")
    mod.decimate_type = "COLLAPSE"
    mod.ratio = max(0.001, min(1.0, ratio))
    mod.use_collapse_triangulate = True
    mod.delimit = set(delimit)
    obj.modifiers.move(len(obj.modifiers) - 1, 0)  # collapse the rest mesh first, then deform
    select_only([obj], obj)
    bpy.ops.object.modifier_apply(modifier=mod.name)
    strip_loose(obj)


def strip_loose(obj):
    """Decimation can leave orphan vertices; drop them (vertex groups survive in the bmesh deform layer)."""
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    loose = [v for v in bm.verts if not v.link_faces]
    if loose:
        bmesh.ops.delete(bm, geom=loose, context="VERTS")
        bm.to_mesh(obj.data)
        obj.data.update()
    bm.free()


def build_lod(lod, parts, arm):
    """parts: {'body': [meshes], 'kit': [meshes]} -> {'body': obj, 'kit': obj} merged, skinned, decimated."""
    suffix = lod["name"]
    prior = arm.data.pose_position
    arm.data.pose_position = "REST"  # bake rigid-prop world matrices from the rest pose
    bpy.context.view_layer.update()
    merged = {}
    try:
        for part, objs in parts.items():
            copies = []
            for o in objs:
                c = duplicate_for_lod(o, suffix)
                if c.parent is not None and c.parent.type == "EMPTY":  # rigid prop on a socket
                    skin_rigid_to_bone(c, arm, c.parent.parent_bone)
                else:
                    add_armature_modifier(c, arm)
                    parent_to_armature(c, arm)
                copies.append(c)
            if copies:
                merged[part] = merge_objects(copies, f"{part.capitalize()}_{suffix}")
    finally:
        arm.data.pose_position = prior
        bpy.context.view_layer.update()
    cap = lod["max_triangles"]
    total = sum(tri_count(o) for o in merged.values())
    ratio = min(lod["ratio"], (cap * 0.97) / max(1, total))
    for attempt in range(5):
        for o in merged.values():
            decimate_to(o, ratio, lod["delimit"] if attempt == 0 else [])
        total = sum(tri_count(o) for o in merged.values())
        if total <= cap:
            break
        ratio = max(0.001, (cap * 0.9) / total)
    if total > cap:
        raise KitError(f"{suffix}: {total} triangles exceed the {lod['tier']} cap {cap} after decimation; re-author (no silent overflow)")
    for o in merged.values():
        limit_and_normalise(o)
    return merged, total


def export_glb(path, objs):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    select_only(objs, objs[0])
    kwargs = dict(filepath=str(path.resolve()), export_format="GLB", use_selection=True, export_skins=True,
                  export_apply=False, export_materials="EXPORT", export_image_format="AUTO", export_yup=True,
                  export_cameras=False, export_lights=False, export_extras=True,
                  export_animations=True, export_animation_mode="NLA_TRACKS")
    try:
        bpy.ops.export_scene.gltf(**kwargs)
    except TypeError:  # property renamed in another Blender version: retry with the stable subset
        for k in ("export_animation_mode", "export_extras"):
            kwargs.pop(k, None)
        bpy.ops.export_scene.gltf(**kwargs)


def export_lod_glb(out_dir, kit_id, lod, objs, clip_names):
    path = Path(out_dir) / lod["name"] / f"{kit_id}-{lod['name'].lower()}.glb"
    export_glb(path, objs)
    doc, _ = read_glb(path)
    names = [a.get("name") for a in doc.get("animations", [])]
    if sorted(names) != sorted(clip_names) and len(names) == 1 == len(clip_names):
        # Blender can export a generic name ("Animation"); tools/performance_glb.py repairs the JSON the same way.
        rename_glb_animations(path, clip_names)
        doc, _ = read_glb(path)
        names = [a.get("name") for a in doc.get("animations", [])]
    if sorted(names) != sorted(clip_names):
        raise KitError(f"{lod['name']}: exported animation names {names} differ from recipe clips {clip_names}")
    return path, art_check_glb(path)


def load_repo_tools(tools_dir):
    sys.path.insert(0, str(Path(tools_dir).resolve()))
    import blender_vat  # repo module (imports vat, studio, produce)
    import produce
    import studio
    return blender_vat, studio, produce


def validate_budget_vat(lod, receipt):
    minimum_motion = 3 if lod["tier"] == "distant" else 5
    parts = receipt["parts"]
    triangles = receipt["triangles"]
    if (type(triangles) is not int or not 1 <= triangles <= lod["max_triangles"]
            or len(parts) != 2
            or any(type(part["triangles"]) is not int or part["triangles"] <= 0 for part in parts)
            or sum(part["triangles"] for part in parts) != triangles):
        raise KitError(f"{lod['name']}: expected two nonempty VAT parts within the triangle budget")
    for part in parts:
        moved = part["moved_corners"]
        if type(moved) is not int or not minimum_motion <= moved <= part["triangles"] * 3:
            raise KitError(f"{lod['name']}: {part['object']} requires at least {minimum_motion} moving VAT corners, found {moved}")


def bake_vat(repo, out_dir, lod, parts, arm, clip, vat_cfg, source_glb):
    blender_vat, studio, produce = repo
    start = vat_cfg.get("start", clip["frame_start"])
    end = vat_cfg.get("end", clip["frame_end"])
    if clip["frame_start"] > start or clip["frame_end"] < end or not 2 <= end - start <= 240:
        raise KitError(f"VAT frames {start}-{end} must lie inside clip {clip['frame_start']}-{clip['frame_end']} and span 2..240 frames")
    objects = [parts["body"], parts["kit"]]  # neutral_crowd_fixture requires exactly two parts
    vat_dir = Path(out_dir) / lod["name"] / "vat"
    if vat_dir.exists():
        raise KitError("Use a new output; preserve previous evidence: " + str(vat_dir))
    vat_dir.parent.mkdir(parents=True, exist_ok=True)
    arm.data.pose_position = "POSE"
    set_clip(arm, clip)
    bpy.context.scene.frame_set(start)
    receipt = blender_vat.export_parts(objects, vat_dir, start, end, vat_cfg["fps"], lod["max_triangles"], False)
    clear_clip(arm)
    validate_budget_vat(lod, receipt)
    if source_glb is not None:
        receipt["source_sha256"] = studio.digest(source_glb)
    if "atlas" in vat_cfg:
        import vat as repo_vat
        atlas = vat_cfg["atlas"]
        sealed = repo_vat.attach_maps(vat_dir, atlas["albedo_path"], atlas["roughness_path"])
        for kind, name in repo_vat.MAP_NAMES.items():
            if sealed["files"][name] != atlas[f"{kind}_sha256"]:
                raise KitError(f"vat.atlas.{kind}: map changed during export")
        receipt["vat_sha256"] = studio.digest(vat_dir / "vat.json")
    produce.write_json(vat_dir / "blender-sampling.json", receipt)
    return vat_dir, receipt


# --------------------------------------------------------------------------------------------------
# Main pipeline
# --------------------------------------------------------------------------------------------------
def attach_item(group, item, recipe, arm, body, sockets, ground_t, signature):
    """Import one wardrobe/gear item, register it to the base, bind it. Returns (meshes, kind)."""
    objs, actions = import_with_actions(item["path"])
    meshes = mesh_objects(objs)
    if not meshes:
        raise KitError(f"{group}/{item['id']}: no mesh")
    if not item["already_registered"]:
        normalise_group(objs, item.get("units") or recipe["units"], item.get("orientation") or recipe["orientation"], actions)
        apply_world(objs, ground_t)
    item_arms = [o for o in objs if o.type == "ARMATURE"]
    if item["mode"] == "prebound":
        if len(item_arms) != 1 or rig_signature(item_arms[0]) != signature:
            raise KitError(f"wardrobe/{item['id']}: prebound garment skeleton/rest pose differs from the base")
        for mesh in meshes:
            for mod in mesh.modifiers:
                if mod.type == "ARMATURE":
                    mod.object = arm
    for helper in [x for x in objs if x.type in ("ARMATURE", "EMPTY")]:
        for child in [c for c in meshes if c.parent == helper]:
            mw = child.matrix_world.copy()
            child.parent = None
            child.matrix_world = mw
        bpy.data.objects.remove(helper, do_unlink=True)
    for a in actions:
        bpy.data.actions.remove(a)
    for k, mesh in enumerate(meshes):
        if item["mode"] != "prebound":
            apply_non_armature_modifiers(mesh)
        mesh.name = item["id"] if len(meshes) == 1 else f"{item['id']}.{k + 1:02d}"
        mesh.data.name = mesh.name
        if item.get("material"):
            mat = bpy.data.materials.get(item["material"]) or bpy.data.materials.new(item["material"])
            mesh.data.materials.clear()
            mesh.data.materials.append(mat)
        if item["mode"] == "transfer":
            transfer_weights(mesh, body, arm, item["smooth_iterations"])
            check_weights(mesh, arm, mesh.name)
        elif item["mode"] == "prebound":
            parent_to_armature(mesh, arm)
            check_weights(mesh, arm, mesh.name)
        else:
            sock = sockets.get(item["socket"])
            if sock is None:
                raise KitError(f"gear/{item['id']}: socket {item['socket']} unresolved (bone {recipe['sockets'][item['socket']]['bone']!r} missing); remap it in recipe.sockets or use --list-bones")
            attach_rigid(mesh, sock, item["offset_m"], item["rotation_deg"])
    return meshes, ("rigid" if item["mode"] == "rigid" else "skinned")


def run(args):
    recipe_path = Path(args.recipe).resolve()
    recipe_dir = recipe_path.parent
    global ALLOW_MISSING
    ALLOW_MISSING = bool(args.validate_only and args.dev)  # draft recipes may be schema-checked before parts exist
    ledger_root = args.repo_tools.resolve().parent / RESEARCH_PATH if args.repo_tools else None
    recipe = validate_recipe(json.loads(recipe_path.read_text(encoding="utf-8")), recipe_dir,
                             dev=args.dev, ledger_root=ledger_root)
    if args.validate_only:
        print("KIT_RECIPE_VALID", json.dumps({"id": recipe["id"], "lods": [l["name"] for l in recipe["lods"]], "dev": args.dev, "missing_files_tolerated": MISSING_FILES}))
        return
    need_bpy()
    out = Path(args.out).resolve() if args.out else None
    if out is not None and out.exists():
        raise KitError("Output already exists; use a new versioned folder (previous evidence is preserved)")
    repo = None
    if any(l["format"] == "vat" for l in recipe["lods"]) and not args.no_vat and not args.list_bones:
        here = Path(__file__).resolve().parent
        tools = args.repo_tools or (here if (here / "blender_vat.py").exists() else None)
        if tools is None or not (Path(tools) / "blender_vat.py").exists():
            raise KitError("VAT bake needs the repo tools: pass --repo-tools <Historic-Battles>/tools (or copy this script into tools/), or use --no-vat")
        repo = load_repo_tools(tools)

    warnings = []
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = recipe["animation"]["fps"]

    # 1. Base rig + body
    base_objs, base_actions = import_with_actions(recipe["base"]["path"])
    arm, body, base_skinned = find_base(base_objs, recipe["base"])
    if args.list_bones:
        for b in arm.data.bones:
            print("BONE", b.name, "<-", b.parent.name if b.parent else None)
        return
    normalise_group(base_objs, recipe["units"], recipe["orientation"], base_actions)
    ground_t = place_on_ground(base_objs, base_skinned, recipe["units"].get("fit_height_m"))
    if abs(ground_t.to_scale().x - 1.0) > 1e-9:
        for a in base_actions:
            scale_action_translations(a, ground_t.to_scale().x)
    lo, hi = rest_bounds(base_skinned)
    height = hi.z - lo.z
    env = recipe["units"]["height_envelope_m"]
    if not env[0] <= height <= env[1]:
        raise KitError(f"Body height {height:.3f} m outside review envelope {env}")
    if abs(lo.z) > 1e-3:
        raise KitError("Feet not on Z=0 after normalisation")
    spec = recipe["base"]
    if spec["expected_bones"] is not None and len(arm.data.bones) != spec["expected_bones"]:
        raise KitError(f"Expected {spec['expected_bones']} bones, found {len(arm.data.bones)}")
    missing = [b for b in spec["required_bones"] if b not in arm.data.bones]
    if missing:
        raise KitError("Required bones missing: " + ", ".join(missing))
    probe = recipe["orientation"].get("facing_probe")
    if probe:
        a, b = (arm.data.bones.get(n) for n in probe)
        if a is None or b is None:
            raise KitError("orientation.facing_probe bones missing")
        if (b.head_local - a.head_local).y > -0.01:
            raise KitError("Character does not face -Y after normalisation (facing_probe failed); fix orientation in the recipe")
    signature = rig_signature(arm)
    sig_digest = signature_digest(signature)
    for i, m in enumerate(base_skinned):
        apply_non_armature_modifiers(m)
        check_weights(m, arm, m.name)
        m.name = "Body" if m is body else f"Body.{i:02d}"
        m.data.name = m.name

    # 2. Animation clips (base actions, optionally exact-skeleton donor actions)
    if recipe["animation"].get("donor"):
        import_donor_actions(arm, recipe["animation"]["donor"], recipe["units"], recipe["orientation"], ground_t)
    clips = collect_clips(arm, recipe)

    # 3. Sockets, wardrobe, gear
    sockets = make_sockets(arm, recipe["sockets"])
    parts = {"body": list(base_skinned), "kit": []}
    garments, rigid, evidence_rows = [], [], []
    for group in ("wardrobe", "gear"):
        for item in recipe[group]:
            meshes, kind = attach_item(group, item, recipe, arm, body, sockets, ground_t, signature)
            (rigid if kind == "rigid" else garments).extend(meshes)
            parts["body" if item["vat_part"] == "body" else "kit"].extend(meshes)
            evidence_rows.append({"group": group, "id": item["id"], "mode": item["mode"], "socket": item.get("socket"),
                                  "evidence": item["evidence"], "rights": item["rights"],
                                  "file_sha256": digest(item["path"]), "meshes": [m.name for m in meshes]})
    bpy.context.view_layer.update()
    lod0_objs = base_skinned + garments + rigid
    merged_materials = merge_duplicate_materials(lod0_objs)
    mats = style_materials(recipe, lod0_objs)
    if recipe["stage_compat"].get("enabled"):
        apply_stage_compat(recipe, lod0_objs)

    # 4. Fit check
    fit = None
    if garments and not args.skip_fit:
        fit = fit_report(arm, body, garments, clips[0])
        if not fit["zero_overlap"]:
            msg = "garment/body triangle overlaps present: review before approval"
            if args.strict_fit:
                raise KitError(msg)
            warnings.append(msg)

    # 5. LODs
    out.mkdir(parents=True)
    sockets_present = [s for s in sockets.values() if s is not None]
    clip_names = [c["name"] for c in clips]
    outputs, budget_assets, lod_rows, stage_info = {}, {}, [], None
    for lod in recipe["lods"]:
        profile = TIER_PROFILES[lod["tier"]]
        asset_id = f"{recipe['id']}-{lod['name'].lower()}"
        row = {"lod": lod["name"], "tier": lod["tier"], "format": lod["format"], "asset_id": asset_id}
        merged = None
        if lod["name"] == "LOD0":
            tris = sum(tri_count(o) for o in lod0_objs)
            if tris > lod["max_triangles"]:
                raise KitError(f"LOD0: {tris} triangles exceed cap {lod['max_triangles']}; no silent downgrade")
            target, group_objs = lod0_objs, [arm] + sockets_present + lod0_objs
        else:
            merged, tris = build_lod(lod, parts, arm)
            target = list(merged.values())
            group_objs = [arm] + target
        row.update({"triangles": tris, "vertices": sum(len(o.data.vertices) for o in target),
                    "materials": count_materials(target), "resident_bytes_estimate": resident_bytes_estimate(target)})
        coverage = bone_coverage(target)
        row["bones_with_geometry"] = len(coverage)
        if lod["name"] == "LOD0":
            lod0_coverage = coverage
        elif len(coverage) < 0.7 * len(lod0_coverage):
            lost = sorted(lod0_coverage - coverage)
            warnings.append(f"{lod['name']}: decimation removed all geometry dominated by {len(lost)} bones (e.g. {lost[:6]}); review silhouette or raise the triangle budget")
        if row["materials"] > lod["material_budget"]:
            warnings.append(f"{lod['name']}: {row['materials']} materials exceeds proposed budget {lod['material_budget']} (KIT-CUSTOM; the repo defines no material budget)")
        skipped = False
        if lod["format"] == "glb":
            path, structure = export_lod_glb(out, recipe["id"], lod, group_objs, clip_names)
            row.update({"file": str(path.relative_to(out)), "sha256": digest(path), "structural_check": structure})
            outputs[lod["name"]] = path
            if lod["name"] == "LOD0":
                row["bones"] = len(arm.data.bones)
                if recipe["stage_compat"].get("enabled"):
                    stage_info = stage_compat_report(path)
                    warnings.extend("stage_compat: " + p for p in stage_info["problems"])
        elif repo is None:
            row["status"] = "skipped (--no-vat)"
            skipped = True
        else:
            clip = next(c for c in clips if c["name"] == recipe["vat"]["clip"])
            vat_dir, vrec = bake_vat(repo, out, lod, merged, arm, clip, recipe["vat"], outputs.get("LOD0"))
            row.update({"vat_dir": str(vat_dir.relative_to(out)), "vat_sha256": digest(vat_dir / "vat.json"),
                        "vat_triangles": vrec["triangles"], "vat_unique_vertices": vrec["unique_vertices"],
                        "texture_bytes": vrec["texture_bytes"], "parts": vrec["parts"]})
            row["resident_bytes_estimate"] = vrec["texture_bytes"] + vrec["unique_vertices"] * (12 + 12 + 8 + 16 + 8)
        if not skipped:
            entry = {"tier": lod["tier"], "triangles": row.get("vat_triangles", tris),
                     "estimated_resident_bytes": int(row["resident_bytes_estimate"]), "animation": profile["animation"]}
            if lod["tier"] == "full":
                declared = recipe.get("declared", {})
                entry["facial_detail"] = bool(declared.get("facial_detail", False))
                entry["authored_materials"] = bool(declared.get("authored_materials", False))
            budget_assets[asset_id] = entry
        lod_rows.append(row)

    counts = {t: sum(1 for e in evidence_rows if e["evidence"]["tier"] == t) for t in EVIDENCE_TIERS}
    receipt = {
        "status": "candidate", "kit_id": recipe["id"], "family": recipe["family"], "recipe_sha256": digest(recipe_path),
        "recipe_status": recipe["status"], "dev_run": bool(args.dev), "reviewer": recipe.get("reviewer", ""),
        "blender": bpy.app.version_string, "height_m": round(height, 4),
        "rig": {"bones": len(arm.data.bones), "signature_sha256": sig_digest},
        "base_sha256": digest(recipe["base"]["path"]),
        "evidence_ledger_sha256": recipe["evidence_ledger_sha256"],
        "clips": [{k: v for k, v in c.items() if k != "action"} for c in clips],
        "sockets": {k: (v is not None) for k, v in sockets.items()}, "materials_used": mats, "materials_merged": merged_materials,
        "parts": evidence_rows, "evidence_part_counts": counts, "fit": fit, "lods": lod_rows,
        "stage_compat": stage_info, "warnings": warnings, "review_required": REVIEW_REQUIRED,
        "publication_approved": False, "historical_approved": False, "visual_approved": False,
    }
    if stage_info and stage_info["ok"] and fit:
        # Measured data only: this is the object tools/stage_character.py reads as report["cloth_witness"].
        receipt["cloth_witness"] = {"source": "blender_kit_export.fit_report", "fit": fit, "garments": [g.name for g in garments]}
    write_json(out / "kit-receipt.json", receipt)
    write_json(out / "budget-assets.json", {"schema": 1, "note": "Merge into the `assets` map of a character_budget.py input; facial_detail/authored_materials stay false until reviewed.", "assets": budget_assets})
    if "LOD0" in outputs:
        side = {"status": "candidate", "output_sha256": digest(outputs["LOD0"]), "height_m": height, "bones": len(arm.data.bones),
                "blender": bpy.app.version_string, "recipe_sha256": receipt["recipe_sha256"], "review_required": REVIEW_REQUIRED}
        if "cloth_witness" in receipt:
            side["cloth_witness"] = receipt["cloth_witness"]
        write_json(outputs["LOD0"].with_suffix(".json"), side)
    print("NATIVE_KIT_EXPORT", json.dumps({"kit": recipe["id"], "lods": [{k: v for k, v in r.items() if k in ("lod", "triangles", "materials", "file", "vat_dir", "status")} for r in lod_rows], "warnings": warnings}), flush=True)


def parse_args(argv):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--recipe", type=Path, required=True)
    p.add_argument("--out", type=Path, help="New output folder (must not exist)")
    p.add_argument("--repo-tools", type=Path, help="Historic-Battles/tools (provides blender_vat, vat, studio, produce)")
    p.add_argument("--no-vat", action="store_true", help="Skip baked-vertex LODs")
    p.add_argument("--validate-only", action="store_true", help="Validate recipe and hashes without Blender")
    p.add_argument("--list-bones", action="store_true", help="Import the base, print the bone hierarchy and exit")
    p.add_argument("--skip-fit", action="store_true")
    p.add_argument("--strict-fit", action="store_true", help="Fail on any garment/body triangle overlap")
    p.add_argument("--dev", action="store_true", help="Allow candidate-unreviewed recipes and unpinned files (technical run only)")
    a = p.parse_args(argv)
    if not a.validate_only and not a.list_bones and not a.out:
        p.error("--out is required")
    return a


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    try:
        run(parse_args(argv))
    except KitError as exc:
        print("KIT_ERROR", exc, file=sys.stderr, flush=True)
        raise SystemExit(2)


if __name__ == "__main__":
    main()

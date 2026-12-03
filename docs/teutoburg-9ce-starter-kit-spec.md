# Teutoburg 9 CE Starter Kit Spec (Blender kits for Historic-Battles)

Status: **candidate / unreviewed.** Nothing here is a historical, visual or publication approval. It was drafted on 2026-12-02 from a read-only inspection of `ProhibitedTV/Historic-Battles` plus general scholarship, which is labelled as such.

## 0. How to read this document

Two separate labelling systems are used. Do not mix them.

**Provenance of a technical statement**

| Tag | Meaning |
|---|---|
| `[REPO]` | Read directly from repo code or docs on 2026-12-02. The file is named. |
| `[KIT-CUSTOM]` | Defined by this kit, not by the repo. Change it freely, but record the change. |
| `[BELIEVED]` | Probably true, not verified in the repo. Verify before relying on it. |

**Historical evidence tier** (the repo's `evidence-first.md` discipline: direct attestation / strong inference / period-supported reconstruction / unsupported speculation; confidence is kept separately for presence, appearance, identity and event association)

| Tier | Meaning in this spec |
|---|---|
| **Attested** | A physical find or a primary text names the thing. Only presence of the object type is claimed, never complete appearance, colour, prevalence or ownership. |
| **Inferred** | Strong institutional or practice inference, or a dated comparator from outside the site. Appearance is a period-supported reconstruction. |
| **Speculative** | Plausible but unsupported. Allowed only as clearly neutral placeholders. |

Rules carried over from the repo (`research/equipment-evidence.json` `review_rules`, `docs/archaeological-equipment-evidence.md`):

- Visual, nonfunctional assets only. No weapon specifications, no fabrication or performance instructions.
- Find density is not equipment prevalence. Do not infer unit-wide uniformity.
- Do not read corrosion as original appearance.
- No unit colours, emblems or names are invented. Legion XVII is a strong inference, XVIII is named by the Caelius inscription, XIX by Tacitus. The repo records no verified emblems or colours (`research/roman-legion-roster.md`).
- Kalkriese is early Imperial conflict. Its exact identification with AD 9 remains debated (`research/equipment-evidence.json`, `research-summary-2026`). Kit labels must say "Kalkriese-type" and never "the Varian army's kit".
- `approved_assets` in the repo ledger is empty. Every output of this kit stays a candidate (`status`, `publication_approved: false`, `review_required: true`).

---

## 1. Shared base rig and modular socket standard

### 1.1 Units, axes, orientation

| Item | Standard | Basis |
|---|---|---|
| Blender scene units | Metric, scale 1.0, 1 BU = 1 m | `[REPO]` `blender_vat.py` data is metres |
| Source unit conversion | `metres`, `decimetres`, `centimetres`, `millimetres` accepted. The MakeHuman source is decimetres, and the repo converts with `Vector((v.x, -v.z, v.y)) * 0.1` | `[REPO]` `blender_human_core.py`; `[KIT-CUSTOM]` factor table |
| Blender world | Z-up, character faces **-Y**, feet at Z = 0, bounds centred on X/Y | `[REPO]` implied by the repo's axis map and MakeHuman conversion |
| glTF | +Y up, character faces **+Z** (Blender export with `export_yup`) | glTF convention |
| Godot | Model front **+Z**. The VAT converter maps Blender (x, y, z) to Godot (x, z, -y) with winding reversed, so Blender -Y front becomes Godot +Z | `[REPO]` `blender_vat.py` |
| Height envelope | 1.35-2.15 m for an adult, review fit height 1.7 m as the foreground scale reference | `[REPO]` `blender_character_assemble.py`; `stage_character` / foreground docs |

Correction to an earlier informal note: "-Z forward" is the wrong shorthand. In Blender the front is -Y. In glTF and Godot it is +Z.

### 1.2 Base skeleton

- Shared skeleton: the CC0 MakeHuman default skeleton used by the repo today, **163 bones** `[REPO]`.
- Names evidenced in repo code: `head`, `neck01`, `spine03`, `spine05`, `foot.L`, `foot.R`, `upperarm*.L`, `clavicle.L`, `lowerarm01.L`, `upperarm01.R`. Anything else below is `[BELIEVED]`: run `--list-bones` against the real base and remap sockets in the recipe.
- `[BELIEVED]` chain: `root > spine05 (pelvis end) > spine04 > spine03 > spine02 > spine01 > neck01 > head`, limbs `clavicle > upperarm01/02 > lowerarm01/02 > wrist > fingers`, `upperleg > lowerleg > foot > toe`.
- **One skeleton for every kit.** Rest skeleton must match exactly: bone names, parents and rest matrices rounded to 5 decimals. This is the rule `tools/blender_character_assemble.py` and `tools/blender_rig_reuse.py` enforce, and it is what lets animation clips be reused `[REPO]`. The exporter writes `rig.signature_sha256` into `kit-receipt.json` so kits can be compared.
- Roman and Germanic kits share the same base meshes and rig. Variation comes from height and head selection (repo cast targets: 64 bodies, 128 heads, 84 wardrobe sets; family splits: roman-legionary 20/40/24, germanic 24/48/32) `[REPO]` `research/cast.md`.

### 1.3 Sockets `[KIT-CUSTOM]`

Sockets are Empties named `SOCKET_*`, parented to a bone, and exported as glTF nodes. Default table (bone names `[BELIEVED]`, overridable in `recipe.sockets`):

| Socket | Bone | Anchor | Used by |
|---|---|---|---|
| `SOCKET_head` | `head` | bone_center | helmets, hats, hair caps |
| `SOCKET_hand_R` | `wrist.R` | bone_head | pilum, framea, spear |
| `SOCKET_hand_L` | `wrist.L` | bone_head | secondary hand props |
| `SOCKET_forearm_L` | `lowerarm01.L` | bone_center | scutum, Germanic shield (offset from the arm, not the hand) |
| `SOCKET_back` | `spine03` | bone_center | pack, baggage props |
| `SOCKET_hip_R` | `spine05` | bone_head | gladius and scabbard (with an offset) |
| `SOCKET_hip_L` | `spine05` | bone_head | dagger or secondary belt prop |

Rules:
- Each rigid prop is exported with its origin at its attachment point, in metres, with its own sensible forward axis. The recipe offset and rotation fine-tune it.
- Rigid props are skinned 100% to the socket's bone in LOD builds so they survive merging and baking.
- Socket names are stable API. Never rename them. Add new ones with a `SOCKET_` prefix.

### 1.4 Garments and weight transfer `[KIT-CUSTOM]` (policy), `[REPO]` (precedent for garments sharing one skeleton)

- Garments are authored over the base body in rest pose, with the same unit and orientation as the base, or declared per recipe.
- Skinning: Data Transfer vertex groups from the body mesh, `POLYINTERP_NEAREST`, evaluated in REST pose. Then smooth (default 2 iterations), limit to **4 influences**, and normalise.
- Checks that must pass: every vertex weighted, weights sum to about 1, at most 4 influences, and every vertex group maps to a skeleton bone.
- Pre-bound garments (`mode: prebound`) are accepted only when the rest skeleton signature matches.
- Fit: BVH overlap report between garment and body. Overlaps produce a warning, and `--strict-fit` makes them fatal. They never get silently "fixed".
- Garment panels follow the repo's sewn-panel hypothesis (`docs/roman-panel-tunic.md`: two quadrangular panels sewn at shoulders and sides) as a generic hypothesis, not a measured Roman tunic.

### 1.5 Triangle, material and LOD budgets

Triangle budgets `[REPO]` (`docs/character-render-budget.md`, `tools/character_budget.py`; provisional, no GPU capacity claim):

| LOD | Tier | Max triangles | Animation | Delivery |
|---|---|---|---|---|
| LOD0 | full | 80,000 | skeletal-full | rigged GLB |
| LOD1 | middle | 12,000 | skeletal-reduced | rigged GLB |
| LOD2 | far | 1,200 | baked-vertex | VAT directory |
| LOD3 | distant | 160 | baked-vertex | VAT directory |

Tier selection `[REPO]`: full if featured, in focus, <= 12 m or >= 180 px tall. Middle if >= 60 px. Far if >= 16 px. Distant below that. Global limits: 40,000 identities, 12,000,000 triangles, 2 GiB shared asset bytes, 32 full actors, 192 middle actors. The full tier also needs `facial_detail` and `authored_materials` declared true by a human. Over budget exits with code 2. Asset ids must match `[a-z0-9][a-z0-9-]{0,70}`.

Material-slot budgets are **Proposed, not in repo** `[KIT-CUSTOM]`: full 12, middle 6, far 2, distant 1. The repo defines no material-slot budget, so exceeding these only warns.

LOD building:
- LOD1 is decimated from the LOD0 skinned result (COLLAPSE, UV and material delimit, capped, with retries). It never silently overflows its cap.
- LOD2 and LOD3 are two merged parts, `Body_LODn` and `Kit_LODn` (see section 4), decimated to the cap.
- The repo's own `blender_refine.py` says never to decimate rigged characters in its static pipeline. The kit does it only as a technical candidate step, and warns when decimation removes all geometry dominated by 30% or more of the bones, so limbs and props cannot vanish unnoticed.
- Every LOD must be re-reviewed in motion. The exporter makes no quality claim.

### 1.6 `stage.json` and `art.py check-glb` requirements `[REPO]`

`tools/art.py check-glb` (the exporter re-implements the same logic and re-runs it on each GLB):
- valid GLB header and chunk lengths; JSON chunk first; `asset.version == "2.0"`; non-empty `meshes` and `scenes`;
- no `uri` in buffers or images (self-contained, with an embedded BIN chunk);
- reports meshes, materials, skins and animations. `accept-glb --role character` additionally requires skins and animations, and materials.

`tools/stage_character.py split` (only needed for the foreground / close-up path):
- a sidecar `<glb>.json` next to the GLB with matching `output_sha256` and a truthy `cloth_witness`;
- exactly one material whose name contains `Woven cloth engineering study` with an embedded PNG `baseColorTexture`; exactly 1 image and 1 texture (2 with an eye texture);
- skins and animations present.
It writes `candidate.glb`, `cloth.png`, `cloth-normal.png` and `stage.json`. `stage.json` carries `geometry_sha256`, `cloth_sha256`, `cloth_normal_sha256` and `publication_approved: false`. `neutral_crowd_fixture.verify_foreground` needs those three digests to match, a GLB with skins >= 1, animations >= 1 and meshes >= 2, and Godot witnesses with projected height >= 180 px at <= 12 m.

Kit support:
- `stage_compat.enabled: true` renames the cloth material, embeds a **measured** cloth PNG (sha256-pinned in the recipe), and writes the `output_sha256` / `cloth_witness` sidecar. Verified here against a copy of the repo's real `stage_character.split` with synthetic assets: it accepted the kit's LOD0 GLB.
- `cloth_witness` is only written when a measured texture is supplied. The kit never fabricates one.
- `engine/character_study.gd` additionally expects an AnimationPlayer with a clip containing `NeutralArmStudy`, skin materials named `Neutral anatomical*`, and hair/eye material names. The kit exports clip names unchanged, so name the clip `NeutralArmStudy` if the foreground loader is to be used.
- **Limit** `[REPO]`: the neutral foreground loader is built around the MakeHuman study pipeline (exact cloth/skin/eye names, one AnimationPlayer). New kits are expected to need loader changes and are not drop-in there.

---

## 2. Kit A: Early Augustan Roman legionary (Legions XVII-XIX)

Context `[REPO]`: Augustan era 9 CE; rule for `roman-legionary` in `art/character-evidence.json` is "Augustan clothing and independently reviewed mail or Kalkriese-type plate armor; no later standardized imperial kits. No unsupported color or issue-frequency claims." Unit-specific kit differences between XVII, XVIII and XIX are **not** established. All three share one kit and differ only by identity metadata.

Evidence sources in the repo ledger (`research/equipment-evidence.json`): `rost-wilbers-2010` (Gladius XXX, DOI 10.3989/gladius.2010.0006), `schroeder-2025`, `schroeder-petri-zerbe-2022` (CT of Kalkriese shields; only the abstract was inspected), `kalkriese-conservation` and `fraunhofer-ct` (2018 articulated plate armour), `harnecker-2008` (Kalkriese 4) and `harnecker-mylo-2011` (Kalkriese 5; item-level review pending). Reviewed references: `rost-2010-armour-fittings` (p.127 fig.10: crest holders and laminated armour fittings), `rost-2010-mail-and-dress` (p.128 fig.11: mail, belt fittings, dress hardware), `rost-2010-face-mask` (pp.130/132 fig.16: iron face mask with bronze edging, not a universal infantry helmet).

Historical details marked "external" below come from general scholarship, not the repo. Verify them against the item-level catalogues before approving any asset.

| Component | Tier | What is claimed | Limits and notes |
|---|---|---|---|
| Tunic (*tunica*) | Inferred | Short-sleeved or sleeveless wool tunic, belted | Colour and weave unknown. Use the neutral wool material. `docs/roman-panel-tunic.md` is a generic hypothesis. |
| *Lorica hamata* (mail) | **Attested** (presence) | Mail remains at Kalkriese (`rost-2010-mail-and-dress`) | Cut, length, sleeve form, shoulder doubling and ring size are not attested. A visual proxy only. Do not count rings or simulate links. |
| Early *lorica segmentata*, Kalkriese type | **Attested** (presence) | Articulated plate armour found at Kalkriese in 2018, CT-scanned (`kalkriese-conservation`, `fraunhofer-ct`) | Complete outline is not established (`rost-2010-armour-fittings` limit). External: it is an early form with differences from Corbridge types. No licensed scan is acquired, so authored geometry is a proxy. Do not combine it with a mail shirt on the same figure. |
| Helmet: Montefortino | Inferred | Bronze, rounded bowl, button knob, cheek guards | External: long-lived, in use into the Augustan period. |
| Helmet: Coolus (Coolus-Mannheim) | Inferred | Bronze, hemispherical bowl, small neck guard, cheek guards | External: Augustan-era. Preferred default. |
| Helmet: Weisenau (Imperial-Italic) | **Speculative at 9 CE** | Iron or bronze, deeper neck guard, brow ridge | External and `[BELIEVED]`: early Imperial-Italic forms appear in this period but dating is debated. Treat as optional and flag it in the receipt. |
| Helmet fittings | **Attested** (presence) | Crest holders and an iron face mask (`rost-2010-armour-fittings`, `rost-2010-face-mask`) | Neither establishes a complete infantry helmet. The face mask must not become the default helmet. Crest and plume colours unknown. |
| *Scutum* (curved shield) | Inferred | Long, semi-cylindrical wooden shield with a boss (spindle or round) | Kalkriese shield CT exists (`schroeder-petri-zerbe-2022`) but only the abstract was reviewed. Facing colour and emblems are **unknown**. Use an unpainted or neutral face. The later rectangular box scutum is an anachronism. |
| *Caligae* | Inferred | Hobnailed open boots | Kalkriese 4 catalogues footwear (`harnecker-2008`) but item-level review is pending. Hobnail layout is not modelled. |
| *Cingulum* (belt) | Inferred (fittings **Attested**) | Belt with metal fittings (`rost-2010-mail-and-dress`) | Plate layout and apron strap length are unestablished. Later Flavian-type plates are anachronistic. |
| Mainz-type *gladius* | Inferred | Short sword in a scabbard, worn on the right hip | Gladius XXX covers Kalkriese weapons. Pompeii-type is a later form. Nonfunctional visual prop only. |
| *Pilum* | Inferred | Long spear with an iron shank | Nonfunctional visual prop. No dimensions beyond silhouette needs, no weighting or design details. |
| Cloak / *sagum* | Speculative | Rectangular wool cloak | Optional. Colour unknown. |
| Pack / baggage | Inferred (presence **Attested** in the assemblage) | `rost-2010-baggage` p.123 | The ledger holds baggage reconstruction. Do not reconstruct complete objects or assign them to a person. |
| Unit insignia, *aquila*, *signa*, shield blazons | **Held** | Not modelled | Held in the repo ledger. Out of scope for the starter kit. |

**Anachronisms to avoid** (all later than 9 CE or unattested for this context):
- Corbridge-type or Newstead-type *lorica segmentata*, and any plate armour that looks like a film "Roman soldier".
- Imperial-Gallic helmets, and later Imperial-Italic variants with heavy reinforcing crossbars.
- The rectangular "box" scutum, and uniform red tunics, shields or cloaks. Colours are unknown.
- Pompeii-type gladius and Flavian or later belt plates.
- Eagle, thunderbolt or legion-number shield emblems and fixed per-legion marks.
- Muscle cuirasses on rank-and-file legionaries, and kilts of pteruges as standard wear.
- Uniform appearance across a century. The repo states that issue frequency must not be asserted.

Recipe: `battles/rome/009-teutoburg-forest/art/kits/roman-legionary-a/example-roman-legionary.json` (mail variant). To produce the segmentata variant, replace the `lorica-hamata` entry with a `lorica-segmentata-kalkriese` entry and evidence `["kalkriese-conservation", "fraunhofer-ct"]`. Never wear both.

---

## 3. Kit B: Germanic coalition warrior

Context `[REPO]`: `art/character-evidence.json` rule is "Illustrative early first-century north European wool/leather clothing; avoid Viking-era imagery and uniform tribal identity. Specific regional textile reconstruction needs further evidence." `research/northern-material-culture.json` states no tribal costume, colours or insignia are inferred from geography. It holds Germanic garments (they need an independently reviewed pattern), sheepskin, tribal roster, regional footwear, northern jewellery and the Lønne tubular dress. `rost-wilbers-2010` p.134: scarcity of Germanic material does not establish absence of equipment. There is **no Attested Germanic garment at the Teutoburg site in the repo ledger**, so almost everything below is Inferred or Speculative from regional comparators, which are mostly Danish and North German bog finds, some of them later.

Repo comparators: Huldremose, Lønne Hede (measured: 2/2 twill, 8-9 threads/cm, yarn about 0.8 mm, `measured-art-inputs.json`) and Tacitus *Germania* 17 as a **later** (c. 98 CE) literary comparator. Textile swatches in the repo (`wool-plain`, `wool-twill-neutral`, `wool-red-blue-check`, `wool-basket-neutral`, `wool-striped-shawl`, `wool-checked-tabby`) are "illustrative, not measured".

| Component | Tier | What is claimed | Limits and notes |
|---|---|---|---|
| Wool tunic / shirt | Inferred | Knee-length or shorter tunic, wool | Pattern is **held** until independently reviewed. The Lønne tubular dress is held. Start from the generic two-panel proxy. |
| Trousers (*bracae*) | Inferred (later comparators) | Wool trousers, fitted or loose | External `[BELIEVED]`: Danish and North German bog trousers (e.g. Thorsberg) are later than 9 CE. Offer as an optional layer. |
| Cloak and fibula | Inferred (cloak), Speculative (fibula type) | Rectangular wool cloak pinned at the shoulder | External: *Germania* 17 mentions cloaks with a brooch or thorn. The repo holds `roman-fibula` (Augustan Aucissa-type comparanda from Paris). A Germanic fibula type is **not** chosen. |
| Footwear | Speculative | Simple leather shoes or wraps | Regional footwear (Rønbjerg comparator) is held. Use a neutral leather shoe proxy. |
| Shield | Inferred (shape), Speculative (decoration) | Flat plank or wicker-and-wood shield: round, oval, hexagonal or rectangular with a spindle or iron boss, held horizontally by a central grip | External `[BELIEVED]`: boss finds come from Roman Iron Age graves and bogs, many later than 9 CE. No uniform shield shape per tribe. No painted designs. |
| *Framea* (spear) | Inferred (type), Speculative (details) | Spear with a short, narrow iron head | External: *Germania* 6 (later). Do not model barbs, sockets or construction. Nonfunctional visual proxy. |
| Sword, axe | Speculative | Rare, optional | Do not give every warrior a sword. Presence is not established as common. |
| Mail or helmet (rare) | Speculative | At most a few captured or individually owned pieces | Reuse the Roman proxies only for clearly flagged individuals. Never as a coalition-wide standard. |
| Hair, beard, face | Speculative | Neutral variation from the shared heads | No hairstyle (for example a "Suebian knot") is asserted as typical. |
| Fur / sheepskin | **Held** | Not modelled in the starter kit | Held in the repo ledger. |
| Tribal identity, colours, tattoos, war paint | **Unsupported / held** | Not modelled | The repo forbids tribal costume and colours inferred from geography. |

**Anachronisms to avoid:** Viking- or Migration-period items (horned or winged helmets, round shields with Viking boss and rim, Frankish *francisca* axes, long-sleeved mail hauberks as standard), fantasy tribal paint and furs, matching tartan clan colours, and Roman-looking armour used as a standard Germanic kit.

---

## 4. VAT crowd compatibility `[REPO]`

The far and distant tiers are baked-vertex animation. The exporter does not re-implement the format. It delegates to the repo's own `blender_vat.export_parts` (via `--repo-tools`), so the output is what `neutral_crowd_fixture.py` and `engine/vat_asset.gd` consume. The exporter never edits the repo.

Directory contents (`LOD2/vat/`, `LOD3/vat/`):

| File | Content |
|---|---|
| `mesh.json` | Vertices, normals, indices, optional UVs, optional colours. Model-local, Y-up, metres. |
| `positions.rgba32f`, `normals.rgba32f` | Little-endian float32 RGBA, width = unique vertices, height = frames - 1 (the closing frame is dropped). |
| `vat.json` | `schema 1`, `format "rgba32f-le"`, width, height, fps, `period_seconds`, `max_displacement_m`, triangles, `texture_bytes`, files with sha256, `publication_approved: false`. |
| `blender-sampling.json` | Multipart receipt: parts, `moved_corners`, `vat_sha256`, `source_sha256` (added by the exporter), `status`. |

Hard constraints (`vat.py`, `blender_vat.py`, `neutral_crowd_fixture.py`):
- **Exactly 2 parts**, body then garment/kit. This is why the kit builds `Body_LODn` and `Kit_LODn`. Every wardrobe or gear item is assigned `vat_part: body` or `kit` (default `kit`).
- Triangles <= **1,200** (far). The distant tier (<= 160) is used when `count >= 38,720` or triangles <= 160. A count of 38,720 or more with more than 160 triangles is rejected.
- Each part needs `moved_corners >= 5` (far) or `>= 3` (distant). A part below the motion minimum fails export before the kit receipt or budget fragment is written. The intermediate VAT bake is retained for diagnosis.
- 3-8,192 unique vertices, 2-2,048 samples, integer fps 1-120 (`export_parts` limits to fps 1-60 and 2-240 frames), texture pair <= 128 MiB.
- **The loop must close**: the last sampled frame equals the first within 1e-4 or the bake fails with "Animation loop not closed". Author idle and march clips as seamless loops, and let the exporter use the clip's own frame range. In testing, a hand-written `start`/`end` that landed mid-cycle was the cause of this error.
- Colours come from `material.diffuse_color` (4 components in 0-1). The exporter mirrors each Principled base colour into `diffuse_color`.
- Output must be a **new** folder. The fixture and exporter both refuse to overwrite evidence.
- Optional PBR atlas (`atlas-albedo.png`, `atlas-roughness.png`: power-of-two, 16-4096, same size, full UVs) can be attached via `vat.attach_maps`. Supply both recipe-relative map paths (`vat.atlas.albedo` and `vat.atlas.roughness`) with their corresponding `albedo_sha256` and `roughness_sha256` pins. The exporter checks both copied digests and reseals the sampling receipt after attachment.
- Counts accepted by the fixture: 1,024, 10,000, 38,720, 40,000. Resolutions 640x360, 1920x1080, 3840x2160. `cell_m` 2-64. It needs `--idle-confirmed` and takes `~/.historic-battles-anubis.lock`. Run the fixture only on the real checkout.
- **Woodland palette caveat** `[REPO]`: `engine/woodland_population.gd` with `woodland_palette=true` demands exact body colour (.8, .8, .8), cloth colour (.38, .35, .30), exact triangle counts per tier (existing candidates have 1,127 and 147) and a `sole-support.json`. New kits will not pass that path without engine and data changes. Use the default vertex-colour path (`ambient_vat.gdshader`) until that is extended.
- Spatial batching `[REPO]`: `spatial_vat_batch.gd` uses 16 m cells, MultiMesh custom data and a shared clock.

---

## 5. Exporter: `blender_kit_export.py`

Place it next to the repo's `tools/` (it auto-finds `blender_vat.py` there), or point `--repo-tools` at that folder. It works alongside `tools/blender_refine.py` (which is for static GLB and rejects armatures). The two do not overlap: use `blender_refine.py` for static props, and this script for the rigged kit.

```
blender -b --python-exit-code 1 --python tools/blender_kit_export.py -- \
    --recipe battles/rome/009-teutoburg-forest/art/kits/roman-legionary-a/example-roman-legionary.json \
    --out    /path/to/roman-legionary-a-v1 \
    [--repo-tools tools] [--no-vat] [--validate-only] [--list-bones] \
    [--skip-fit | --strict-fit] [--dev]
```

| Flag | Effect |
|---|---|
| `--validate-only` | Schema-check the recipe. Works with plain `python3` (no Blender). With `--dev` it tolerates missing part files. |
| `--list-bones` | Print the base rig's bones so sockets can be mapped. |
| `--dev` | Allow `candidate-unreviewed` recipes and unpinned hashes. A real run needs `status: reviewed-compatible`, a reviewer, and sha256 pins. |
| `--no-vat` | Skip LOD2/LOD3 bakes. |
| `--strict-fit` / `--skip-fit` | Make garment/body overlaps fatal, or skip the check. |

Outputs under `--out` (must not exist): `LOD0/<id>-lod0.glb` and `.json` sidecar, `LOD1/<id>-lod1.glb`, `LOD2/vat/`, `LOD3/vat/`, `budget-assets.json` (a `character_budget.py` assets fragment; `facial_detail` / `authored_materials` stay false unless declared) and `kit-receipt.json` (evidence counts per tier, fit report, warnings, all approvals false, `review_required: true`).

Recipe schema `[KIT-CUSTOM]` (schema 1, `recipe_type: "modular-kit"`): `id`, `family`, `status`, `reviewer`, `units`, `orientation`, `base`, `wardrobe[]`, `gear[]`, `sockets`, `lods[]`, `animation`, `vat`, `materials`, `stage_compat`, `declared`. Every wardrobe or gear item needs `id`, `file`, `sha256`, `rights`, and `evidence { tier, source_ids }` from the episode equipment and northern material-culture ledgers. Reviewed-compatible recipes require concrete rights and origin, a source for inferred claims, and a reviewed item-level reference plus a scope note for attestation. See `battles/rome/009-teutoburg-forest/art/kits/roman-legionary-a/example-roman-legionary.json`.

### Test status (honest)

- Compiles with `python3 -m py_compile`.
- Smoke-tested on **bpy 5.3.0** (the PyPI wheel). Blender 4.x was **not** available, so 4.x behaviour is untested. `blender_vat.py` uses `mesh.corner_normals`, which `[BELIEVED]` needs Blender 4.1+.
- Test fixtures are a synthetic box-man rig with 20 invented bones, not the MakeHuman rig and not Roman geometry. They prove plumbing only.
- Passing: recipe validation; unit and orientation normalisation (a decimetre / +Y-facing `.blend` base gave the same height and rig signature as the metre original); weight transfer and 4-influence limits; rigid sockets; LOD0/LOD1 GLB export through the `art.py check-glb` logic; LOD2 VAT via a copy of the repo's `blender_vat` plus `vat.verify`; `character_budget.allocate` accepting the generated assets fragment; the repo's real `stage_character.split` accepting a stage-compat LOD0.
- Not tested: real MakeHuman base, real 163-bone names, LOD3 bake, the Godot loader, `neutral_crowd_fixture.py` end to end (it needs Godot and the checkout), `.blend` sources with Y-up, animation donor reuse, atlas attach.
- In the synthetic run the LOD2 body part had 0 moved corners (the decimator removed limb geometry). The original exporter reported that failure as a warning. The motion gate now rejects it before budget publication.

---

## 6. Open items and custom details to review

1. **Bone names and hierarchy** are `[BELIEVED]` beyond those listed in section 1.2. Run `--list-bones` on the real base before trusting sockets.
2. **Material budgets** are proposed only. The repo has none.
3. **Recipe schema, sockets, weight policy, fit check and stage-compat mode** are all `[KIT-CUSTOM]`. They need the maintainer's review.
4. **Historical claims marked "external"** are from general scholarship, not the repo ledger. Several ledger items (Harnecker 2008/2011, Schröder-Petri-Zerbe 2022) are explicitly "item-level review pending" or "abstract only".
5. **No approved assets exist** in the repo ledger. Every part is a proxy and needs an independent human review of silhouette, attachment and motion clearance.
6. **Blender version**: the repo installs Blender via apt in CI (version not pinned in what was read). Pin one and re-run the smoke test on it.
7. **Woodland palette and the foreground loader** are tied to the MakeHuman pipeline and need engine work before kits drop in.
8. **Atlas baking** is not implemented. The default look is vertex colours.
9. **Rights**: the recipe demands a rights statement for each part. Do not import scans, museum meshes or third-party models without recorded licences.

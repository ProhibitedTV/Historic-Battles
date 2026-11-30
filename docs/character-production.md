# Character production — Teutoburg
The cast plan expands into 288 unique concept orders: 64 bodies, 128 heads, 84 wardrobe sets and 12 horses. Twelve bodies receive hero detail upgrades. These are candidate tasks, not finished 3D assets.

```powershell
python tools/character_orders.py 009-teutoburg-forest --out D:\Historic-Battles\art
python tools/art.py plan 009-teutoburg-forest --cast-orders
python tools/art.py concepts 009-teutoburg-forest --cast-orders --limit 8 --revision EXACT_CACHED_SDXL_SHA --out D:\Historic-Battles\art
python tools/art.py sheets 009-teutoburg-forest --cast-orders --out D:\Historic-Battles\art
```
Limit selects the first N orders (raise it to extend batch); cached valid candidates are reused. No automatic promotion or new model downloads. Generate on Anubis only when explicitly ready. Review period evidence in character-evidence.json; image concepts alone are not historical evidence. Independently build/rig each modular part using reviewed topology, not blind image-to-mesh for a human rig.

Blender assembly:
```powershell
blender --background --python tools/blender_character_assemble.py -- --recipe reviewed-recipe.json --out assembled.glb
```
Recipe schema 1, status reviewed-compatible, reviewer, family, parts in body/head/wardrobe order; each part has kind, family, relative file, sha256 and rights. Exact rest-bone hierarchy and world transforms are mandatory. Skin weights and materials checked, donor parts rebound to body armature, output scale checked. Candidate remains unapproved; check visible seams, garment penetration, deformation and historical fit. Body mesh must already omit covered geometry as appropriate; this tool does not automatically remove it. Native Blender integration remains unverified. No actual models are supplied by this commit.

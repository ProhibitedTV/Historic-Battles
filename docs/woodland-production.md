# Woodland visual production

The authored Teutoburg candidate lives in battles/rome/009-teutoburg-forest/scenes/woodland-study.tscn. It uses continuous seeded uneven terrain, scattered branched trees, varied crown volumes, Forward+ lighting/fog and a moving camera. It is **not approved**: procedural tree geometry and soil color are technical stand-ins. The reusable woodland component defaults to rejecting absent reviewed tree meshes/soil material; only the explicitly marked study enables the fallback. The soil shader accepts base color, normal and roughness maps. Use reviewed tree mesh variants and approved textures before creating production scenes. This is illustrative woodland, not a reconstruction of precise historical terrain.

Native candidate command:
```powershell
python tools/forward_fixture.py --godot "C:\path\Godot_console.exe" --out "D:\Historic-Battles\woodland-test"
```
12 frames at 320x180 in a disposable isolated Forward+ project, two sample frames, luma and motion checks, a known non-silent audio cue, decoded audio and cleanup checks. These are technical gates, not a photorealism score. The original 225-frame preview baseline remains independent.

Character refinement (Blender required, no GPU model downloads):
```powershell
blender --background --python tools/blender_rig_reuse.py -- target.glb donor.glb candidate.glb --action Walk
blender --background --python tools/blender_character_materials.py -- candidate.glb material-candidate.glb --cloth-slot Tunic --armor-slot Mail
```
Requires explicit reviewed target/donor files, matching skeleton hierarchy and rest matrices, and skinned geometry. This is exact-skeleton animation reuse, not general retargeting or automated rig generation. Material assignment preserves linked texture maps and adjusts default roughness/metallic response only. Review real material maps, weights, deformation, physical scale and dated equipment references. No actual character assets shipped or approved. Native Blender tests pending.

Anubis dispatcher checks installed executable paths, dependency versions, cached snapshot identities/presence and GPU availability before stages; native backend loading is still definitive. Delivery provenance now includes original narration and metadata hashes. Listening review:
```powershell
python tools/listening_review.py "D:\Historic-Battles\009-teutoburg-forest-cinematic" --reviewer "Reviewer" --notes "Actual listening review notes"
```
Checks ASR, WAV and final mix hashes. Requires actual human listening; never treats ASR as proof of correct pronunciation or voice identity.

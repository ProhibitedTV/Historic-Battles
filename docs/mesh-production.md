# Static asset refinement and visual review

Adapted Afterhours TripoSR worker at source commit 107cefdc244c39106fa830359024f6a2f1c78871; reuse that existing checkout and compatible Python environment rather than clone again. The model, DINO configuration, U2Net segmentation weights and concept are pinned. Explicitly cache them before offline execution. Only work orders flagged mesh_candidate are eligible. Generated GLBs are vertex-colored, unscaled candidates, not reviewed production assets. Example (replace all placeholders):

```powershell
python tools/mesh.py 009-teutoburg-forest woodland-oak --out D:\Historic-Battles\art --source C:\existing\TripoSR --revision MESH_SHA --dino-revision DINO_SHA --mask-sha256 MASK_SHA --concept-sha256 CONCEPT_SHA --reviewer Reviewer
blender --background --python tools/blender_refine.py -- D:\candidate.glb D:\oak-lod1.glb --height-metres 18 --ratio 0.5
python tools/art.py check-glb 009-teutoburg-forest --file D:\oak-lod1.glb
```

Blender static refinement preserves existing material textures, scales and decimates geometry, and can adjust unlinked roughness. It is not a neural PBR texture baker. Do not use static reconstruction/decimation for characters: approved skeletons, skinned meshes and animations must come from a dedicated rigged workflow. Generation and Blender native runs are unverified.

After rendering, extract actual footage:
```powershell
python tools/visual_review.py extract D:\Historic-Battles\009-teutoburg-forest-cinematic
```
Review every shot and the full film for scale, materials, cloth, foliage, shadow, fog, motion, facial/rig artifacts and historical plausibility. The approve command binds a human reviewer to the actual video and frame hashes; it is not automatic perceptual scoring or publication approval.

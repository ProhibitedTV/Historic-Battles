# Anubis historical art department

Use a dedicated CUDA-enabled Python environment with diffusers, transformers, accelerate, safetensors, huggingface-hub, Pillow and compatible torch. Reuse the SDXL cache from Afterhours when possible; do not copy modern game assets. Explicit download with variant fp16 and appropriate model terms; record the exact 40-hex checkpoint revision. Example:
```powershell
python tools/art.py plan 009-teutoburg-forest
python -c "from huggingface_hub import snapshot_download; print(snapshot_download('stabilityai/stable-diffusion-xl-base-1.0'))"
python tools/art.py concepts 009-teutoburg-forest --revision <exact-40-hex-revision>
python tools/art.py sheets 009-teutoburg-forest
```
Replace the revision placeholder before running. Concept files and contact sheets are episode-local under dist/art/<episode>. Outputs are cached by work order, code, settings and checkpoint with verified hashes; never automatically promoted. One GPU worker at a time. The SDXL stage is implemented; image-to-mesh and rig production are not yet integrated. Afterhours TripoSR yields vertex-colored unscaled static meshes, not production-ready PBR characters; use a reviewed external mesh/rig workflow until a pinned reconstruction pipeline is integrated.

```powershell
python tools/art.py check-glb 009-teutoburg-forest --file "D:\reviewed\oak.glb"
python tools/art.py accept-glb 009-teutoburg-forest --file "D:\reviewed\oak.glb" --id oak-v1 --role vegetation --reviewer "Reviewer" --license "Documented rights" --origin "Documented origin"
python tools/produce.py audit 009-teutoburg-forest
```
Accept only after actual inspection of scale, orientation, PBR maps, silhouette, historical fitness, skinning, animation and rights; structural GLB check is not a full validator. Character intake requires skin + animation. Add authored scene and dependencies to catalog separately. Godot import and render acceptance are still required.

Reusable scripts staged at res://camera_track.gd, res://crowd.gd, res://atmosphere.gd. Camera motion is deterministic relative to fixed delta; distant crowd script is static authored placement with gentle idle sway, not skeletal animation. Close actors need approved rigs and AnimationPlayer tracks. Atmosphere uses Forward+ volumetric fog and screen-space effects; lighting still needs authored directional/area lights and shot review. Map and close-up production scenes are not implemented yet.

The final assembly extracts a thumbnail candidate from the rendered footage and emits an explicit publication-review checklist. It does not synthesize or mix a score yet. CI now attempts a fixed Godot 4.4.1 headless script parse; native Forward+ render remains separate.

Optional shot sound_bed references a cataloged episode or shared asset with role sound; FFmpeg loops and mixes at reduced level under narration. The geographical context overlay accepts a reviewed map texture and labeled normalized points; no historical map texture is bundled. Actor track plays an approved AnimationPlayer clip and supports offset/rate. These are reusable components, not completed scenes. No approved soundtrack is bundled; pronunciation guidance is manual, not automated ASR validation.

# Independent episode contract

Every battle lives under battles/<era>/<globally unique episode-id>/.
- episode.json: reviewed draft narration, source IDs, ordered shots, voice instructions, optional scene path per shot.
- asset_manifest.json: files with path, sha256, source, license, role, reviewer, status="approved"; shared_packs lists explicitly selected objects with id and manifest_sha256 (exact SHA-256 of the shared manifest). An updated shared pack cannot silently change an old episode. All dependencies (textures, scenes, shaders, scripts, animations, etc.) must be listed. Asset paths are relative to the catalog root and under assets/ or scenes/. Hashes are checked before copying and after staging.
- assets/: exclusive episode models, textures, rigs, terrain, props.
- scenes/: authored Godot .tscn; every cinematic shot points to one approved scene, with current Camera3D and authored lighting. Scene root receives shot_seconds and shot_seed metadata before entering tree; animation scripts may use these. Use deterministic fixed-frame animation; no interactive gameplay.
- research/: source ledger, evidence and uncertainty.
- art/: work orders, contact sheets, reviews.
- audio/: narration direction, music and SFX source notes; generated tracks remain local.

The cinematic profile refuses missing/unapproved scene or asset files, never silently substitutes the schematic demo, stages only explicitly listed assets in an isolated disposable Godot project, imports assets, requires Forward+, and uses lossless PNG frames before FFmpeg encoding. Preview and cinematic outputs have separate namespaces. Asset review status is human-authored; the checker verifies integrity and required fields, not artistic quality or licensing truth. No episode is approved for upload automatically.

Realism acceptance: physically based roughness/metallic/normal textures, correct historical period and physical scale, varied rigged people and believable motion, natural terrain, grounded props and vegetation, physically plausible light direction, soft shadow/contact cues, atmosphere and depth, purposeful camera motion, no clipped geometry, obvious repetition or missing material. Review frame contact sheets and the complete encoded video; retain reference provenance. Forward+ TAA is enabled; authored scenes own shadows, environment, fog and lighting. Do not equate a successful render with photorealism. Future profiles may use higher resolution or supersampling; start at 1080p/30.

PNG frames are deleted after successful shot encode; failed shots retain frames until retry. Scratch check is conservative (raw RGBA equivalent). Run only one GPU job on Anubis at a time. The initial cinematic profile has no approved production scenes; preview remains schematic.

# Production acceptance

Transfer Afterhours lessons: immutable content manifests, pinned checkpoints, staged GPU jobs, cache provenance, native engine tests, asset reuse before generation, and no silent fallback. Use authored sequences rather than gameplay AI; measure visual quality by shot reviews, not just import success.

1. Research: source ledger per historical claim; distinguish attested, inferred, and speculative. No invented quotations presented as history. Use only licensed or original meshes, music and voices.
2. Audio: audition one recurring narrator; CustomVoice speaker + per-line instructions initially. Pin the checkpoint; review pronunciation, tone, consistency and clipping. Consider a licensed original synthetic reference with Qwen Base voice cloning if continuity needs improvement.
3. Art department: epoch-specific modular kit (terrain, trees, clothing, shields, footwear, helmets), verified dimensions, textures, rig and LODs. No NightGrid modern props. Shared assets by era, episode shots reference catalog IDs. Generate and approve in small batches, record rights and checksums.
4. Cinematography: replace schematic silhouettes with validated rigged GLBs, instanced distant crowds (MultiMesh), close-up actors, deterministic animation tracks, camera cuts, physically grounded terrain and atmosphere. Avoid graphic spectacle. Label illustrative scenes. Use Forward+ once profiling supports it.
5. Render: 1080p/30 fps, per-shot PNG sequence and encoded intermediate (avoid AVI size limit), audio first, frame counts driven by measured WAV lengths. Check local disk and VRAM; stop on failures, no competing Anubis jobs.
6. Post: add separately licensed score and ambience, mix to target loudness, check intelligibility, generate thumbnail, captions, metadata, credits. Human source/visual/audio review before marking publishable. No automated uploads. Use YouTube synthetic content disclosure when required.
7. Planned episodes: Teutoburg (9 CE), Alesia (52 BCE, Republic prequel), Milvian Bridge (312 CE), Adrianople (378 CE). Historical evidence and editorial requirements determine episode length; pilot is a short proof of workflow, not a final documentary.

Initial limitations: no photorealistic historical assets, no battle choreography, no music/SFX or thumbnail generator. Godot visual outputs require a local GPU acceptance run. LLM output is untrusted draft material.

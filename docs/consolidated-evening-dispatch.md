# Consolidated evening dispatch

Use one clean pinned checkout in WSL and an existing GIS-capable Python environment with rasterio, numpy and Pillow. The dispatcher refuses daytime starts (07:00–19:00 America/Denver), a foreign Historic Battles lock, multiple GPUs, non-RTX-3060 GPU, or reported compute processes. The Windows WDDM graphics process list may be incomplete: the operator must also confirm no other workloads (including NightGrid) own the GPU. Do not clear a stale lock until the owning process and its children are confirmed stopped.

Required: config JSON with actual Godot/Windows console bridge paths, ffmpeg, ffprobe, min_vram, existing sealed narration/music, exact survey and forest sources. Scratch must be Windows-visible and its parent already exists. Archive parents must exist. Choose fresh revision-specific campaign and experiment roots; restart the same revision with the exact same paths to recover. Do not reuse a different revision's sealed plan.

```bash
python tools/production_dispatch.py \
 --expected-revision "$HB_REVISION" --config "$HB_CONFIG" --audio "$HB_AUDIO" --inputs "$HB_INPUTS" --forest "$HB_FOREST" \
 --campaign "$HB_CAMPAIGN" --out "$HB_EXPERIMENTS" --scratch "$HB_SCRATCH" \
 --source "$HB_HUMAN" --eyes "$HB_EYES" --acquire-human --acquire-eyes \
 --photographic "$HB_PHOTOS" --acquire-photographic --diversity "$HB_PLANTS" --acquire-diversity \
 --botanical "$HB_FERNS" --acquire-botanical --natural-groves --strand-hair --lighting47 \
 --raw-delivery "$HB_DLL_DELIVERY" --max-count 38720 --idle-confirmed
```

Set HB_REVISION to the exact reviewed 40-character commit, not a branch name. `--film-only` completes or reuses only the mandatory narrated excerpt. The Windows path, configured Godot version and actual PATH ffmpeg/ffprobe binaries are checked before rendering. Recovery discards rebuildable .godot imports but verifies all retained diagnostic bytes.

The primary deliverable is campaign/preview/preview.mp4 and its complete.json checksum seal. All optional experiments are separately sealed. Combined woodland is not automatically promoted. Physical lighting gets 64 warmup frames plus captured frames; experimental raw capture must match the exact commissioned DLL, Windows engine and GL receipt. Production uses PNG. Never infer native performance from software-rendered CI.

## No-capture evening gate
Run the exact same commissioned command with `--preflight-only` first, after 19:00 Mountain. It acquires/releases the ownership lock, verifies the engine and executable dependencies, source receipts, source/output separation, largest sealed shot scratch requirement and archive headroom; it does not render. Run again without that flag only after it succeeds. The ordinary launch repeats this gate. A reported unsupported compute-process query is not proof of GPU idleness and must fail closed. Film-only mode is available to protect the primary deliverable.

## December 1 film-only commission
The exact technically validated film-path revision is `038e42bf15f10cf9f0514a168108fb8dbaff5a54`, retained by branch `production/2026-12-01-film-only`. Its production validation workflow 46736132505 passed all four jobs (117 manifest tests), including native smoke, recovery, survey and Forward+ fixtures. This is a film-candidate execution commission only, not approval of the still-pending optional portraits/woodland, nor approval of a finished historical film. Use detached checkout of the SHA, `--preflight-only` then `--film-only`, only after 19:00 Mountain. Actual Anubis paths, free VRAM, storage and Windows dependencies must still pass preflight. Do not move the frozen branch to later art revisions.

# First look — Anubis overnight batch
This bounded pilot generates 38 SDXL concept images: all 12 existing base reference orders, plus 26 modular character/horse references (two per role/kind). It also exports the 38,720-person nominal cast inventory, full 288-order inventory, immersive film ledger, 1024 px soil PBR candidate, 45-second original procedural ambience candidates, and an optional pinned official-survey render. All outputs remain candidates. No auto-approved meshes, no model downloads, no clone, no release.

Use the existing Python environment that already runs SDXL. From the existing Historic-Battles checkout:
```powershell
git pull --ff-only
python tools/night_one.py --out Z:\Historic-Battles\Production
python tools/night_one.py --out Z:\Historic-Battles\Production --idle-confirmed --launch
```
For WSL use the existing checkout and /mnt/z/Historic-Battles/Production instead. The default cached HF ref is resolved offline to an exact SHA; optionally supply --sdxl-revision <40-hex>. Missing dependencies or weights fail closed. No automatic downloads. The --launch command must be run manually when all other GPU work is idle, including NightGrid. The output root must be writable with 10 GiB free; generation scratch/cache elsewhere also needs space. Do not run Windows and WSL jobs concurrently. If native SDXL environment is not available, stop and locate the existing one rather than installing another.

Optional survey lane: add --survey --godot <existing executable path> to the launch only if rasterio/numpy/ffmpeg are installed. This explicitly downloads the pinned public geographic tile if missing, then produces the native technical survey video. It is not a completed historical environment. On WSL use a compatible Linux Godot executable/display or run the survey lane from Windows with the existing Windows Godot and GIS Python environment.

Review packet: Production/first-look-001/review-packet.zip. Includes contact sheets, metadata and optional survey frame evidence. Original PNG, WAV, terrain and material candidates remain separately on NAS. Check each candidate for historical appropriateness and visual quality; no final character mesh yet. Existing batch is revision-pinned and does not overwrite mismatched art. To resume use the same checkout revision and output root; to revise use a new output root. Any failed stage stops the run. The batch intentionally excludes music model inference, which requires the separate existing ACE-Step environment and matching checkpoint ledger; run that only after this batch is idle, following score-production.md. No full cinematic render until scene/asset and soundtrack review.

With --survey, the optional Anubis terrain study now binds the candidate base color, roughness and normal maps to the actual surveyed mesh and retains the candidate hashes in acceptance evidence. This is a bare-earth material test, not completed photorealistic forest footage. The original CI untextured survey baseline is still separately tested. Do not use a new output root simply to hide failed checks; inspect logs and retain prior output.

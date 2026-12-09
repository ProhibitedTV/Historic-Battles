# Teutoburg rough editorial assembly

The 26-shot film clock (29,550 frames at 30 fps, 985 seconds) is distinct from the five-shot landscape pilot. Review assembly is never a final cinematic render. Use the existing WSL checkout, after the active Anubis campaign exits:

    python tools/editorial_assembly.py 009-teutoburg-forest

Use `python tools/editorial_picture_audit.py --review /path/to/sealed-review --out /path/to/new-audit` to audit every decoded frame of an existing review. The report and contact sheet identify missing-scene slates separately from unexpected gray-plate, exposure or low-variation frames inside candidate footage. New editorial slates show the missing shot name and a centered **FOOTAGE PENDING** title.

The picture audit also reports identical downscaled grayscale runs per shot. A run is flagged when its repeated transitions exceed the native frame auditor's MAX_REPEAT (currently 15); the first frame is included in the zero-based, end-exclusive range. Expected slate runs are retained in JSON but excluded from candidate totals and the freeze column of the timeline. Shot boundaries reset the detector. Static compositions and downscaled luma collisions can trigger flags; inspect source-resolution footage before deciding on retakes. This is a diagnostic, not an automatic rejection or historical approval.

This prints the exact editorial SHA and ordered missing slots without media encoding. Supply a JSON manifest with schema 1, editorial_sha256 from that report, and clips keyed by exact storyboard shot ID. Each entry has shot, status "unapproved-candidate", path relative to the manifest and sha256. Optional narration has path and sha256 of the exact full-length mono 48 kHz signed 16-bit PCM draft narration. Media must be exact-length native 1080p or 4K at 30 fps; no looping, stretching, pilot substitution or automatic promotion.

    python tools/editorial_assembly.py 009-teutoburg-forest --manifest /path/to/media.json --out /path/to/new-review --assemble

Only run assembly once Anubis is idle. CPU encoding is limited to four encoder threads, no GPU rendering or inference. Existing output is never overwritten. Missing slots are visible labeled slates; candidates are permanently labeled unapproved. The optional draft narration does not replace spatial Foley, music or final mix. Final 4K acceptance remains independent. No visual approval is implied by hashes or frame counts.

CI: validate.yml retains all existing jobs and gates on PRs and main pushes, but stops the redundant branch push copy of the same PR validation. No native checks are removed. Other expensive specialized workflows need separate dependency audits before changing their triggers.

## Segment cache and provenance

Each candidate now requires source_revision (40 lowercase hex), receipt_path and receipt_sha256. The JSON receipt binds shot, source_revision, video_sha256, frames, fps and editorial_sha256. This is a provenance declaration, not historical approval. The cache keys include source bytes, encoder version, script hash, frame count and shot label. Corruption is quarantined; valid neighbors are reused. The default cache is adjacent to the output; override with --cache. Do not run concurrent assemblers against one cache. The six chapter counters report candidate coverage only. A native synthetic CI fixture checks actual mux, exact frame duration and one-segment corruption recovery; it is not a cinematic quality test.

# Teutoburg rough editorial assembly

The 26-shot film clock (29,550 frames at 30 fps, 985 seconds) is distinct from the five-shot landscape pilot. Review assembly is never a final cinematic render. Use the existing WSL checkout, after the active Anubis campaign exits:

    python tools/editorial_assembly.py 009-teutoburg-forest

This prints the exact editorial SHA and ordered missing slots without media encoding. Supply a JSON manifest with schema 1, editorial_sha256 from that report, and clips keyed by exact storyboard shot ID. Each entry has shot, status "unapproved-candidate", path relative to the manifest and sha256. Optional narration has path and sha256 of the exact full-length mono 48 kHz signed 16-bit PCM draft narration. Media must be exact-length native 1080p or 4K at 30 fps; no looping, stretching, pilot substitution or automatic promotion.

    python tools/editorial_assembly.py 009-teutoburg-forest --manifest /path/to/media.json --out /path/to/new-review --assemble

Only run assembly once Anubis is idle. CPU encoding is limited to four encoder threads, no GPU rendering or inference. Existing output is never overwritten. Missing slots are visible labeled slates; candidates are permanently labeled unapproved. The optional draft narration does not replace spatial Foley, music or final mix. Final 4K acceptance remains independent. No visual approval is implied by hashes or frame counts.

CI: validate.yml retains all existing jobs and gates on PRs and main pushes, but stops the redundant branch push copy of the same PR validation. No native checks are removed. Other expensive specialized workflows need separate dependency audits before changing their triggers.

# Historical soundtrack production

Each battle owns a score brief with period, culture, research links, uncertainty, instrumental direction, cue seed and a quiet -32 LUFS music target. These are modern original compositions inspired by documented instruments, not claims of exact ancient melodies. Later episode briefs are provisional and need further period-specific research. Use the existing Anubis ACE-Step installation rather than a second clone. No borrowed tunes, named-artist imitation, modern trailer effects or unsupported authenticity claims.

```powershell
python tools/score.py plan 009-teutoburg-forest
python tools/score.py approve 009-teutoburg-forest --file D:\reviewed\frontier-suite.wav --reviewer "Reviewer" --notes "Actual listening and cultural review" --rights "Exact model/output commercial rights evidence" --origin "Original score, documented checkpoint and take" --historical-review D:\reviewed\period-review.json
python tools/score.py verify 009-teutoburg-forest
```

Approval copies a 48 kHz PCM WAV into episode audio/generated/ and records the exact file and brief hashes. Keep generated audio outside Git; retain provenance. The full-length approved cue must cover the actual rendered duration; do not force-loop music. The final movie is mixed once across all cuts, not restarted per shot. FFmpeg loudness normalization, gentle sidechain compression, fades and a peak limiter maintain foreground intelligibility. Human listening review remains mandatory. The narration+ambience mix is untouched during silent smoke tests. Score selection is required for narrated episodes with a brief; absence fails closed. Use original audio cleared for monetized YouTube, not game music or research-only checkpoints.

## Existing ACE-Step candidate generation (WSL)
Use the existing ACE-Step Python environment and Afterhours audio tools checkout. Set ANUBIS_MUSIC_HOME to its installed path; supply the exact SHA256 of nightgrid_music_batch.py and an existing checkpoint.json matching the selected profile. No cloning/downloading is performed. The command takes an exclusive Afterhours music lock; ensure Windows and WSL rendering/TTS jobs are idle. Example (replace paths and hash):

```bash
python tools/generate_score.py 009-teutoburg-forest --out /mnt/z/Historic-Battles/Music --afterhours-tools /path/to/NightGrid-Afterhours/tools/audio --runner-sha256 EXACT_SHA256 --checkpoint-record /path/to/checkpoint.json --profile studio --takes 2 --launch
```

Without --launch this prints the brief only. Candidate generation is not native validated in this repo. Review the exact score and rights before selecting it. 180 seconds is the initial pilot target, not a restriction on mature episodes; adjust briefs and generate longer original suites to cover final narration.

## Teutoburg period-authenticity gate

The Teutoburg brief restricts the acoustic palette and excludes modern orchestration, electronic production, modern functional harmony, and fantasy clichés. The key field is intentionally blank rather than forcing a modern major/minor key. BPM remains an editorial pacing hint, not evidence of historical tempo. The generation prompt includes the structured palette, composition constraints and exclusions. These are original historically informed candidates, not transcriptions of surviving music.

Before approval, a human reviewer must listen to the entire proposed master, confirm that the audible instrumentation and production are plausible, reject anachronistic elements and modern functional harmony, and disclose uncertainty. Supply a JSON file with `brief_sha256` (hash of the exact episode audio/score.json), `sha256` (hash of the exact WAV), `reviewer` (same as --reviewer), `notes` (specific listening observations), and `checks` containing each exact key from historical_review.required_checks with a JSON boolean true. Never fill these automatically or treat a prompt or audio fingerprint as proof of authenticity. Replacing either source invalidates approval. Reject and regenerate unsuitable takes; rights review is separate and mandatory.

This gate does not interrupt an already-running pinned job. Preserve existing candidates as review material; a changed brief requires a new score job namespace. Other episodes retain their provisional briefs pending their own period-specific research and adoption of this policy.

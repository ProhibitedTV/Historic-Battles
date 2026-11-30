# Historical soundtrack production

Each battle owns a score brief with period, culture, research links, uncertainty, instrumental direction, cue seed and a quiet -32 LUFS music target. These are modern original compositions inspired by documented instruments, not claims of exact ancient melodies. Later episode briefs are provisional and need further period-specific research. Use the existing Anubis ACE-Step installation rather than a second clone. No borrowed tunes, named-artist imitation, modern trailer effects or unsupported authenticity claims.

```powershell
python tools/score.py plan 009-teutoburg-forest
python tools/score.py approve 009-teutoburg-forest --file D:\reviewed\frontier-suite.wav --reviewer "Reviewer" --notes "Actual listening and cultural review" --rights "Exact model/output commercial rights evidence" --origin "Original score, documented checkpoint and take"
python tools/score.py verify 009-teutoburg-forest
```

Approval copies a 48 kHz PCM WAV into episode audio/generated/ and records the exact file and brief hashes. Keep generated audio outside Git; retain provenance. The full-length approved cue must cover the actual rendered duration; do not force-loop music. The final movie is mixed once across all cuts, not restarted per shot. FFmpeg loudness normalization, gentle sidechain compression, fades and a peak limiter maintain foreground intelligibility. Human listening review remains mandatory. The narration+ambience mix is untouched during silent smoke tests. Score selection is required for narrated episodes with a brief; absence fails closed. Use original audio cleared for monetized YouTube, not game music or research-only checkpoints.

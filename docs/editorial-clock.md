# Unified editorial clock — Anubis
The existing full-film audio night now compiles one 30 fps / 48 kHz editorial clock from the episode's actual screenplay and storyboard. Each shot retains the lens, framing, motion, lighting, source labels, asset dependencies and ordered voice orders. The cast goal and the current inventory are planning inputs, not rendered cast evidence. No historical event timing or placement is inferred.

Run from the existing clean checkout in WSL:
```bash
python tools/produce.py validate
python -m unittest discover -s tests -p 'test_editorial_clock.py' -v
python tools/film_audio_night.py 009-teutoburg-forest --out /mnt/z/Historic-Battles/Production --job-id teutoburg-editorial-night-002
```
For the actual audio candidates, add `--config /actual/existing/local-config.json --launch --idle-confirmed`. The existing config, cached models, lock and storage/VRAM gates still apply. Do not overlap other Anubis workloads. Use a fresh job ID for changed revision/configuration.

Outputs in editorial/:
- film-clock.json: exact draft frame and sample windows, scene/camera requirements, dialogue order, planned score, cast goal and source hashes.
- narration.wav: measured English lines, silence elsewhere, full draft duration.
- draft-en.srt and draft-voice.json: draft-time captions, exact line offsets and timing provenance. Ancient-language orders reserve five seconds each until real reviewed recordings are available; they remain silent and do not receive misleading audible-speech captions.
- draft-score-map.json: measured candidate cue intersections with every shot. This does not constitute a final music edit or mix.

The clock refuses missing lines, bad checksums, invalid PCM, overlapping captions, or a shot that cannot fit its measured English lines plus ancient-language reserves and gaps. Re-author the draft instead of accelerating speech. ASR exact-token alignment is used when available; otherwise captions are explicitly marked estimated within the measured line. All outputs are editorial candidates, not picture-locked subtitles or publication approval.

## Scene and cast follow-through
Keep the mandatory full-quality visual standard. Author and review each scene's actual camera path, subject blocking, costumes, facial expressions, neutral idle/walk animation, environment and scale references. Validate a native neutral crowd study with persistent identities and spatial VAT batches, measured screen coverage, 1080p/4K render times and VRAM before any large-cast approval. Close, featured and in-focus subjects stay full detail; budget failures must be solved through shot composition or assets, not by deleting identities or lowering required tiers. Do not claim a cast render from a roster or abstract GPU fixture. Keep conflict imagery illustrative and non-specific; no invented event chronology. A completed historical film remains blocked by scene, cast, ancient-language and picture review.

## Frame-resolved performance handoff
The no-launch audio preparation also writes performance-orders.json with every screenplay line, direction, camera and shot frame range. English historical narration is explicitly offscreen; the ten ancient-language orders remain blocked for approved recording and actor binding. No mouth motion is generated from narration or silence.

After actual English audio is synthesized and aligned, frame-performance.json records exact sample intersections at 30 fps, shot-local line ranges, and measured narration RMS/peak for each frame, including silence. It validates the PCM hash, total duration and ancient reserves and joins line windows to the screenplay without guessing durations. Use this data to drive editorial review and future soundtrack automation, not as phonemes or visemes. Face rigs, approved dialogue, actor assignments and performance clips remain independent gates. Both files are sealed in the full draft audio candidate receipt.

# Anubis commissioning runbook — Teutoburg

This run produces review candidates, not a complete historical film. Use the existing clean checkout and commissioned local config. Do not clone again or download replacement models. Do not run concurrently with NightGrid or another GPU job.

## 1. Read-only repository check and CPU preparation

```bash
git status --short
git rev-parse HEAD
python tools/produce.py validate
python -m unittest discover -s tests -v
python tools/film_readiness.py 009-teutoburg-forest
python tools/film_audio_night.py 009-teutoburg-forest --out /mnt/z/Historic-Battles/Production --job-id teutoburg-editorial-night-002
```

Use a new job ID if an earlier job has a different revision or config. Review the 26-shot film clock, 29,550 frames, 47,280,000 audio samples, source labels, cast inventory and required asset orders. This is draft timing, not historical chronology.

## 2. Confirm idle GPU and existing local inputs

```bash
nvidia-smi
df -h /mnt/z/Historic-Battles
```

Set shell variables to real installed paths, not example placeholders: CONFIG (existing commissioned JSON), VAT (existing sealed multipart body/garment VAT directory), GODOT (compatible existing Godot console or configured bridge). If the Windows bridge is selected, export HISTORIC_BATTLES_WINDOWS_GODOT from the commissioned config. Review the configured minimum VRAM; reserve at least 6144 MiB free before each GPU lane. Check actual disk availability. The audio dispatcher additionally checks model revisions, checkpoint ledger and dependencies. The native fixture is a technical study and requires a fresh output folder.

## 3. Full draft English audio and score

```bash
python tools/film_audio_night.py 009-teutoburg-forest --out /mnt/z/Historic-Battles/Production --job-id teutoburg-editorial-night-002 --config "$CONFIG" --launch --idle-confirmed
```

Inspect job-status.json, audio-night-complete.json, editorial/draft-voice.json, draft-score-map.json and the listening reel. Narration uses measured 48 kHz PCM; ancient-language reserves remain silent until reviewed recordings exist. Draft captions are not picture-locked. No forced score looping, and no invented ancient-language output.

## 4. Native animated character scale studies

After audio finishes and GPU memory is free, check the sealed VAT source and run the 1,024-instance 1080p study first. Inspect its native log, actual adapter, retained frames and resource counters before the next stage.

```bash
python tools/neutral_crowd_fixture.py --source "$VAT" --godot "$GODOT" --out /mnt/z/Historic-Battles/Production/crowd-1024-hd --count 1024 --width 1920 --height 1080 --idle-confirmed
```

Before escalating the crowd count, run the mixed 1080p character study using the existing verified staged rig directory (STAGED_RIG: candidate.glb, cloth.png, cloth-normal.png and stage.json). Recheck GPU headroom and inspect actual bone movement, foreground materials, projected reference height and frame evidence.

```bash
python tools/neutral_crowd_fixture.py --source "$VAT" --foreground "$STAGED_RIG" --godot "$GODOT" --out /mnt/z/Historic-Battles/Production/mixed-crowd-1024-hd --count 1024 --width 1920 --height 1080 --idle-confirmed
```

Then, only if resource headroom is acceptable, run 10,000 instances at 1080p, and optionally 40,000 at 4K as documented in [native neutral crowd study](native-neutral-crowd.md). The latter is a stress test that may exceed the film's provisional triangle budget. It is not a mandatory production render, does not establish 40,000 individually approved characters, and must not replace resolution-aware quality assignment. Do not skip the smaller validation steps.

## 5. Review and return evidence

Return the exact revision, job status, acceptance JSON and representative images. A successful candidate run still does not approve historical costumes, distinct identities, scene coverage, ancient-language dialogue, or a final film. Preserve separate native landscape and character studies, and keep the mandatory film quality standard. No unattended publication.

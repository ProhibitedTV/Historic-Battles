# Consolidated post-preview editorial campaign

The merged baseline now commissions four landscape candidates (4,350 frames), three graphic candidates (3,000 frames), exact-duration stereo narration and score, and picture-bound illustrative ambience. The campaign prioritizes the full-duration editorial lane ahead of independent archaeology recovery, optional Blender character generation and optional authorized wildlife intake. Failed shots remain visibly missing; an ambience failure retains the verified stereo base and is reported as a failed lane. No sealed December 1 preview or source audio is regenerated. The entire campaign remains a candidate, not final production approval.

Use the existing candidate checkout at the exact validated revision, with a separate existing Windows-drive-backed scratch directory. The command is plan-only by default:

    wsl -d Ubuntu -u anubis --exec /home/anubis/historic-battles-gis/bin/python /mnt/c/Users/RhythmicCarnage/Desktop/Historic-Battles/tools/editorial_campaign.py --revision EXACT_SHA --scratch /mnt/c/PATH/TO/EXISTING-SCRATCH

Require the full maximum single-shot scratch budget (printed in plan mode), at least 20 GiB free NAS, idle confirmation and the overnight window. Append --launch --idle-confirmed only after reviewing the plan. Optional --human and --eyes point to existing sealed sources; optional --wildlife-inbox points to independently reviewed authorized GLBs. The source acquisition artifacts are not approved for scene import. No actual Anubis retest of the consolidated campaign has occurred.

## Explicit operator-approved daytime editorial production

`--editorial-daytime-approved` authorizes only the full-duration editorial lane during the workday. The original overnight default remains; the flag excludes independent archaeology, character and wildlife lanes. Exact revision, mounted NAS, sealed sources, GPU idle confirmation and exclusive lock, conservative storage and native frame gates remain mandatory. Plan first; append `--launch --idle-confirmed` only after checking the machine. Do not use the flag to run unrelated experiments.

The sealed audio can be reused after a score-brief-only revision if all other editorial clock fields and source hashes are exactly identical, including all cue durations and dialogue. The original and current brief hashes are recorded in the new campaign/mix receipts. Original audio files and prior receipts remain immutable; the older score is not represented as satisfying the revised brief.

## Next production expansion

The existing weather candidate is commissioned for the exact 1,350-frame storm-world environment order. Five native landscape orders total 5,700 frames (190 seconds); with three existing graphics, potential picture coverage is 8,700/29,550 frames. This is illustrative landscape imagery, not a claim of historical weather. Existing contrast, source and native validation remain mandatory. The storm receives no new sound bed until rain-specific sound review is complete.

To avoid rerendering completed work, optionally pass `--reuse-editorial /mnt/z/Historic-Battles/Production/teutoburg-editorial-campaign-7ce379efb129/editorial` after the operator has confirmed the earlier job is finished. The prior clock, source pins, original config and revision, exact shot order, reconstructed cache key, native receipt, video bytes and existing thresholds must match. Copy into the new namespace and retain the original source revision; incompatible or failed shots are rendered normally. No source directory is changed. Reuse of earlier picture is not visual approval of it. The original workday checkout is untouched.

## Incremental campaign isolation
A prospective clip is scheduled and verified before replacing the accepted in-memory clip map. A failed shot is not allowed to poison later independent shots. Graphics reuse prefers the explicit prior editorial namespace, verifies the original clock, exact receipt hashes, complete expected graphics set and native clip duration/resolution, and transfers into the new namespace only after validation. If a prior graphics source fails validation, try the known recovery namespace or regenerate. Original graphics remain untouched. Two regression tests cover rejected-clip isolation and successful commit. This is not a substitute for checking tonight's available local scratch, exact workday completion status or all native frame gates.

## Independent picture and audio recovery
Graphics publication validates the complete expected graphics set before committing it to the existing native picture manifest. Graphics failure is recorded separately and leaves native picture available for assembly. A failed stereo generator retains the exact sealed narration-only review, never substitutes another score or claims stereo success. Failed ambience retains the verified base stereo mix. The normal assembly checks remain mandatory and the outer campaign reports a partial failure if any of these lanes fail. Existing assembled review verification supports both explicit audio modes. No source, frozen audio, editorial clock or native gate changes.

## Recovering graphics in an assembled 4K review

Use the completed editorial directory and an extracted, pinned hosted package after the original campaign exits.

```bash
python tools/recover_editorial_graphics.py --editorial /path/to/completed/editorial --graphics-inbox /path/to/extracted/graphics
```

The recovery command verifies the original media manifest, checks the graphics against the current film clock and copies the verified files by content. This works on NAS mounts that permit writing file contents but reject copying filesystem metadata. The new `review-4k-graphics-*` directory contains a full-clock 3840×2160 candidate and its verification report. It uses the original stereo mix and compatible encoded review segments. Missing shots keep their labeled slates. Use one writer per editorial directory.

The first local 4K campaign rejected `regional-landscape` at an endpoint image check and `storm-world` at decoded frame 181. The retained storm sample shows a low-contrast woodland image at that point. Future survey rejection artifacts retain the first and last source PNGs and the exact source PNG for a decoded-frame exposure rejection. The reported luma statistics identify what crossed the existing thresholds.

## Delivering draft English captions

Use the reviewed assembly and the sealed audio-night directory that supplied its narration. Run on an authorized delivery machine.

```bash
python tools/editorial_caption_delivery.py 009-teutoburg-forest --review /path/to/review --audio-night /path/to/audio-night --out /path/to/captioned-review
```

The delivery includes an English subtitle track, the byte-identical draft SRT sidecar and a report. The tool verifies the full editorial clock and narration binding, compares every encoded audio and video packet with its original, and decodes embedded captions to check cue text and timing before publishing the new directory. The English captions retain their draft status.

Native survey reuse requires the prior sealed campaign resolution to match the requested resolution. Legacy plans without a resolution field are HD-only. UHD campaigns reconstruct the original UHD cache identity and verify its native dimensions and provenance; they never silently reuse an HD survey candidate as native 4K. The editorial assembly may still contain separately labeled, explicitly supplied lower-resolution candidates.

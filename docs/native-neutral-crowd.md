# Native neutral crowd scale study

This is a native Forward+ benchmark using the existing reduced body/garment animated VAT candidate. It is deliberately not historical blocking, a completed battle, or a distinct human cast. Each test instance shares one candidate mesh; the render establishes spatial batch inventory and renderer load, not individual appearance or historical attendance.

Use the existing sealed multipart VAT source (the same source accepted by multipart_vat_fixture.py). No model downloads or re-generation are necessary. With other GPU jobs idle, run the following on Anubis using the actual local paths and a new output for each study:

```bash
python tools/neutral_crowd_fixture.py --source /actual/ambient-vat --godot /actual/godot --out /mnt/z/Historic-Battles/Production/crowd-1024-hd --count 1024 --width 1920 --height 1080 --idle-confirmed
python tools/neutral_crowd_fixture.py --source /actual/ambient-vat --godot /actual/godot --out /mnt/z/Historic-Battles/Production/crowd-10000-hd --count 10000 --width 1920 --height 1080 --idle-confirmed
python tools/neutral_crowd_fixture.py --source /actual/ambient-vat --godot /actual/godot --out /mnt/z/Historic-Battles/Production/crowd-40000-uhd --count 40000 --width 3840 --height 2160 --idle-confirmed
```

The executable must be compatible with the current OS path namespace (or the commissioned Godot bridge). Every invocation acquires the same Historic Battles lock, requires explicit idle confirmation and rejects an existing output. Start with 1,024 then 10,000, inspect results and stop if resource use is unsafe. A 40,000 by 1,200 triangle study could submit up to 48 million source triangles before culling and passes; it is not an approved 12M-triangle film shot. Do not confuse renderer pass counts with the source triangle inventory. The actual film still needs independently reviewed distant representations, real camera coverage, unique cast assets/variation, close skeletal actors and per-shot approval.

Outputs: native.log, first.png, last.png, acceptance.json (native batch counts, transform/custom readback, actual primitive/draw/texture/buffer/video-memory counters, adapter, fixed-frame wall intervals and retained PNG hashes). Timings include movie-writing overhead, not pure GPU time. Native counters prove rendering, not all instances simultaneously visible. The 640x360 CI study is technical only. The mandatory film quality policy is unchanged. No local RTX 3060 results are claimed until executed.

## Mixed character representation
An optional `--foreground /actual/staged-rig` adds a verified, un-reduced skeletal body-and-garment candidate at portrait distance to the same native Forward+ scene as the spatial VAT background. It uses the existing explicit cloth/normal and skin material binding and neutral animation player, not a new generated asset. The study requires changed native bone poses, projected 1.7 m reference height of at least 180 pixels, material witnesses and a visible frame change. It records the source GLB hash alongside crowd counters. A 1,024-instance mixed HD study is added to sourced-assets CI. The scale reference is not measured mesh bounds, the background is a repeated neutral candidate, and this is neither historical blocking nor a production character-quality approval.

```bash
python tools/neutral_crowd_fixture.py --source "$VAT" --foreground "$STAGED_RIG" --godot "$GODOT" --out /mnt/z/Historic-Battles/Production/mixed-crowd-1024-hd --count 1024 --width 1920 --height 1080 --idle-confirmed
```

The existing staged rig directory must contain candidate.glb, cloth.png, cloth-normal.png and stage.json with matching hashes. No replacement model downloads. Review the foreground silhouette, material quality and animation, and the background image before escalating the load.

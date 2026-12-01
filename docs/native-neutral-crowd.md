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

# Neutral performance library

First authored candidate clips on the exact existing fitted MakeHuman-derived tunic control (artifact 15566413632, SHA-256 0e10ab23b8f83d62c5c89e8f78e3ef9736233ad3e2733567d4de5f837c78c972). This lane uses no new motion download or body generation, no local GPU, and makes no claim of historical performance.

- QuietBreathing: 4.8 s, subtle staggered upper torso and head motion.
- AttentiveGlance: 5.6 s, staggered neck/head turn and modest torso follow-through.
- QuietListening: 6.4 s, restrained head tilt and pitch, asymmetrical torso response.

Native Blender checks actual evaluated skin displacement, both foot bone positions, full garment-to-body and nonadjacent garment self-intersections at nine poses per clip, and end-to-start mesh closure. Failing clips retain the receipt and cannot be accepted. Godot checks native skeletal animation import, actual multi-bone motion and loop closure. These are technical checks, not visual performance approval. No approved walking, hand contact, facial performance, cloth simulation or motion-capture claim. The control's facial materials remain under independent review.

Before scene promotion: inspect an actual full-quality moving render, confirm natural acceleration and anatomical arcs, inspect clothing in motion and extend checks between sampled poses. Then commission grounded walking with independently tested stance and swing, contact timing, foot sliding, terrain adaptation and safe ordinary-life prop interactions. Reuse exact skeletons; validate clothing on each target; derive distant motion from approved clips and preserve existing VAT pins. Assign deterministic actor phase variation and do not claim repeated animations are distinct people. All animation is illustrative, not recovered historical movement.

See episode CREDITS.md for attribution. Authored procedural motion, no mocap contributor claimed; inherited source geometry remains credited.

## Native recovery, 2026-12-02

Actual run 46933624722 / artifact 15636866896 passed all 27 Blender pose samples with zero body or cloth self-intersections, zero measured foot drift, and zero mesh loop closure error. All three exported GLBs contained 163 joints and one animation with 489 channels, but the exporter named every active action `Animation`. Godot correctly rejected the missing authored names. The targeted recovery pins all three actual output hashes, changes only the GLB JSON animation name, preserves binary payload and all channel data, records both hashes, and reruns native playback. No duplicate Blender generation is required for this recovery. Visual review and native revalidation remain pending.

## Native moving review and grounded walking preparation

The hosted recovery now renders all three repaired clips in an isolated native Forward+ review stage at 640x360 / 10 fps, retaining full-duration MP4s and exact frame counts. It deliberately does not claim final cinematic or historical approval, and uses the existing candidate embedded materials. `walking_targets.py` supplies ordinary walking world-space stance/swing targets, smooth swing clearance, root-relative loop closure and a measured sole-anchor contact audit for future exact-rig authoring. Its numerical values are screen audition assumptions. The actual 163-bone IK solve, footwear, terrain adaptation, cloth intersections and full-quality moving render remain required before `human-scale` shot binding. A mathematical target pass is not a real skeletal walking pass.

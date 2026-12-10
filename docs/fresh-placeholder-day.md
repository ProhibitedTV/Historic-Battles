# Fresh Teutoburg placeholder picture run

This workday queue commissions three missing editorial slots from their source files. It writes independent, exact-duration 4K30 candidate clips into a fresh NAS job directory. A job can resume its own verified output using the same run ID and exact revision. No earlier video, soundtrack, editorial assembly, or clip cache is an input.

| Queue order | Shot | Editorial slot | New picture |
| --- | --- | --- | --- |
| 1 | Closing reflection | 15:10–15:45 | 1,050 frames from freshly drawn native UHD PNG plates |
| 2 | Regional landscape | 07:15–07:50 | 1,050 native Godot frames, a lower camera aim, reduced uniform fog fill, and irregular trunks, roots and branch silhouettes |
| 3 | Storm world | 08:30–09:15 | 1,350 native Godot frames with reduced fog fill, adjusted camera exposure, the existing rain and wet surfaces, and the new tree geometry |

The landscape candidates use the pinned surveyed terrain, photographic soil and bark maps, full tree and ground-detail budgets, native PNG capture, and Rec.709 finishing. Every delivered frame must pass the existing image gate. The camera and lighting changes are visual hypotheses. Regional landscape previously failed an endpoint image check. The rejected storm capture fell below the contrast threshold in 195 frames beginning at frame 181. The new settings require actual native and visual review.

The latest cut has 18 slate slots. This queue can produce 1:55 of new picture across three of them. The other 15 lack commissioned and reviewed scene packages in this batch. Character, settlement, battle, artifact, map, and credit material stay open where their evidence or assets are incomplete.

## Workday kickoff

Run `tools/run-placeholder-day.ps1` with a fresh `-RunId` and the committed 40-character `-Revision`. Add `-PlanOnly` to check the exact source hashes and space without invoking Godot or FFmpeg. A normal invocation is the deliberate start after other GPU work has ended. The launcher keeps Windows awake for the invocation, streams the log, and releases the sleep request when it exits. The job uses the shared render lock and checks GPU availability before capture.

Plan on roughly four to five hours based on the previous Anubis capture and finishing times. Actual time depends on scene complexity and scratch throughput. Keep the kickoff terminal open. Progress is in `output/day-runs/<run-id>/launch.log`. The NAS job writes `plan.json`, `job-status.json`, `media.json` and `editorial-report.json` under `Z:\Historic-Battles\Production\fresh-placeholder-<run-id>`. Rejected landscape witness images and logs are retained in local scratch. Independent shots continue after a shot fails. The process exits with an error if any commissioned shot fails.

## Refresh the picture inventory

After capture, run the read-only ledger against explicit completed package manifests. For a delivery-machine verification, use:

```bash
python tools/picture_ledger.py 009-teutoburg-forest /path/to/earlier/media.json /path/to/new/media.json --verify-media
```

The optional media check uses FFprobe to count encoded frames and validate dimensions and frame rate, with source bytes rechecked after probing. It counts each editorial slot once even if several candidate versions exist, and distinguishes UHD-encoded availability from HD-only availability. This may be expensive for full-length 4K assets; the default hash-and-receipt inventory is faster but explicitly unprobed. Neither mode certifies native rendering, visual quality, historical accuracy or publication approval. A bad manifest or mismatched media fails the strict inventory instead of inflating coverage.

# Post-preview integrated campaign

This candidate reconciles the independent archaeology tooling from #53 on top of the merged corrected garment, weather, and editorial work. The old garment generator and its workflow are not copied. The December 1 frozen excerpt is verified against its actual SHA-256 and all sealed delivery hashes, never rerendered. The existing English narration and score archive are verified; no audio model is relaunched. The current editorial review uses the narration only; music/Foley mix and character/dynamic domestic shot lanes are not implemented by this dispatcher.

The shared lock is held across the serial archaeology and editorial lanes; successful exact archaeology attempts can be reused. Independent lane failures retain diagnostics. Existing preflight, VRAM, storage, revision and time gates remain. This is an initial integrated campaign, not a complete art-generation queue.

From Windows CMD, with the existing candidate checkout at the exact integrated revision and an existing drive-backed scratch directory (substitute the actual revision and scratch path):

    wsl -d Ubuntu -u anubis --exec /home/anubis/historic-battles-gis/bin/python /mnt/c/Users/RhythmicCarnage/Desktop/Historic-Battles/tools/editorial_campaign.py --revision EXACT_SHA --scratch /mnt/c/PATH/TO/EXISTING-SCRATCH

Plan only by default. Do not append --launch --idle-confirmed until existing work has exited, the exact revision has been validated, and the local storage requirements have been met. No automatic checkout or local execution. The full-duration native landscape rendering itself remains unverified on Anubis.

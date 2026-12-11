# Godot 4.8 migration

The standard native pipeline targets Godot 4.8 stable. The following comparison-only pipelines intentionally keep their existing 4.7.2 editor and checks rather than changing acceptance rules:

- **Woodland GI occlusion:** Exact 4.8 run [48857375160](https://github.com/ProhibitedTV/Historic-Battles/actions/runs/48857375160) failed the matched-input gate against the hash-pinned 4.7.2 controls. To migrate, first produce fresh same-engine controls, independently validate them, and preserve the original comparison artifacts.
- **Woodland bounce:** Exact 4.8 run [48857375318](https://github.com/ProhibitedTV/Historic-Battles/actions/runs/48857375318) reported a negative median shadow-luma change. Recalibrate and independently review the matched render pair on 4.8 before changing the engine pin. The positive-gain and clipping thresholds are unchanged.
- **Strand hair and physical portrait:** Exact 4.8 run [48857375227](https://github.com/ProhibitedTV/Historic-Battles/actions/runs/48857375227) reached the original 4.7.2-specific lighting witness check, which correctly rejected the new engine. Keep reference, physical and wet portraits on the same pinned engine until 4.8 portrait exposure and frame audits are requalified.

Historical raw-capture ABI probes, the independent cinematic lighting comparison and frozen production records are unchanged. A passing software-rendered fixture does not qualify footage or prove Windows RTX delivery performance.

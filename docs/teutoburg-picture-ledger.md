# Teutoburg picture ledger, 3 December 2026

11,100 candidate frames across 10 shots. 18,450 frames lack candidates.

| Shot | Seconds | Candidate picture SHA (prefix) | Required assets | Evidence |
|---|---:|---|---|---|
| opening-relief | 30 | 435b12331e79 | survey-terrain | geoarchaeology, research |
| woodland-life | 35 | Missing | regional-ecology-review, germanic-wardrobes, civilian-rigs | dio, geoarchaeology |
| roman-presence | 35 | Missing | roman-body-rigs, administration-props | paterculus |
| frontier-context | 35 | Missing | context-map | paterculus |
| varus-portrait | 40 | Missing | roman-hero | paterculus, dio |
| arminius-portrait | 40 | Missing | germanic-hero | paterculus, dio |
| roman-ordinary-life | 35 | Missing | roman-body-rigs, cloth-materials | paterculus |
| source-perspectives | 30 | 6defd32c51f0 | source-graphics | paterculus, dio |
| army-count | 40 | 41de8d95c4b0 | cast-count-graphic | paterculus |
| human-scale | 40 | Missing | roman-body-rigs, walking-animation, reviewed-ground | dio |
| materials-life | 35 | Missing | roman-wardrobes, cloth-materials, mail-material | geoarchaeology |
| animals-life | 40 | Missing | horse-rigs, baggage-props | dio |
| regional-landscape | 35 | Missing | survey-terrain, regional-ecology-review | geoarchaeology |
| conflict-introduction | 40 | 326b9ec127ac | source-graphics | paterculus, dio |
| storm-world | 45 | 1e815f5c5a30 | survey-terrain, weather-materials, regional-ecology-review | dio |
| conflict-tableau | 40 | Missing | reviewed-character-rigs, non-graphic-conflict-tableau, weather-materials | paterculus, dio |
| human-impact | 45 | Missing | reviewed-character-rigs, ground-materials | paterculus, dio |
| historical-uncertainty | 35 | 931f10d6ec10 | source-graphics | dio, geoarchaeology, research |
| survey-return | 40 | 598adf503a03 | survey-terrain | geoarchaeology, research |
| artifact-witness | 40 | Missing | reviewed-artifact-reproductions | geoarchaeology |
| ancient-surface | 40 | Missing | stratigraphy-graphic | geoarchaeology |
| interpretation | 35 | eea19d071c8f | source-graphics | research, geoarchaeology |
| roman-response | 40 | Missing | context-map | paterculus, dio |
| quiet-landscape | 40 | a6c78c7a1eae | survey-terrain, regional-ecology-review | research |
| closing-reflection | 35 | 696bc5367bfb | source-graphics | paterculus |
| credits | 40 | Missing | credits-graphics | dio, paterculus, geoarchaeology, research |

## Production order and review

The clock contains 29,550 frames at 30 fps. Every listed SHA identifies a candidate. Publication-approved coverage is zero. Missing rows require the assets and evidence listed alongside them. The prior assembled review still contains gray gaps. The counts above inventory the available shot packages independently of that older edit.

1. **Regional landscape, conflict introduction, storm world.** Capture the missing 35-second opener from the revised canopy camera. Its earlier first frame failed the contrast gate (mean 75.176, standard deviation 7.857) and framed mainly trunks and ground. Assemble the three consecutive shots as a two-minute sequence. Review whether terrain is legible, the transition from evidence graphic to illustrative weather is clear, and the narration and environmental sound carry across the cut.
2. **Woodland life, Roman presence, frontier context.** Build the opening sequence around its existing relief shot. Commission the reviewed civilian garments, administration objects and sourced context map in the ledger. Establish scale through ordinary activity. Keep the modern survey and inferred settlement appearance clearly identified.
3. **Portraits and ordinary life through animals and baggage.** Stage physical gait artifact 15662541745 with its 145-frame and 163-joint contract. Review faces and garment motion under the actual scene lighting; require measured rig attachment and reviewed provenance before equipping foreground cast. Use the ledger's source IDs for narration review.
4. **Conflict tableau and human impact.** Review performances in continuity with storm world. Keep inferred weather and uncertain historical positions distinct from excavated evidence. Validate middle- and far-distance motion at delivery framing.
5. **Artifact witness through credits.** Clear object and stratigraphy sources, maps, credits and rights. Watch the complete cut with its final mix and captions before signing off publication.

The workday regional attempt occupied about 78 minutes from the closing receipt to the retained regional endpoint. The storm interval from that endpoint to its receipt was about 101 minutes. These are local wall-clock estimates including setup and finishing. Budget roughly 80 minutes for this 1,050-frame regional retake. Character, settlement and crowd shots have no comparable measured full-quality benchmark in these receipts.

[Three decoded storm frames](review/teutoburg-storm-workday.jpg) show repetitive spacing and sparse understory. Keep the storm as an editorial candidate pending ecology, temporal and full-resolution review. For every shot require checksum-bound exact-clock media, native capture provenance, technical frame audit, actual image and motion review, historical review and synchronized audio review. Foreground equipment additionally requires material, attachment and wear inspection on the sourced rig.

From PowerShell in this checkout, after explicit launch authorization and confirming the GPU is idle:

```powershell
.\tools\run-placeholder-day.ps1 -RunId regional-canopy-002 -Revision (git rev-parse HEAD) -Landscape regional-landscape
```

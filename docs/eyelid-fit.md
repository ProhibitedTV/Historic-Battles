# Eyelid fit evidence

Measure bilateral triangle contacts and signed near-surface offsets on the actual pinned proxy-fitted eye and anatomical face meshes. Keep the accepted geometry intact while acquiring a 1080p fixed-camera close-up of the full-quality character, with original eye UVs, skin maps and 9,000 geometric strands. The survey is a rest-pose contact measurement, not segmentation of the lid rim, a blink test or visual approval. Review the native clip and contact counts before proposing anatomical changes.

## Actual artifact inspection

CI 46711505408 / artifact 15523267743 rendered white-blue opaque eyes. Exported GLB inspected independently: the frontmost center UV is approximately (0.9353,0.9333), source texel RGBA (182,195,255,0). A CPU depth raster using the actual mesh and UVs produced no iris with opaque sampling, but restored a black central pupil and brown iris when alpha-zero texels were rejected. Source geometry and UVs unchanged. Native source-alpha scissor restores the underlying pupil; this intentionally omits transparent corneal shell shading rather than pretending opaque cornea is correct. New native fixture requires both eye alpha binding and dark/brown pixels in both projected eye windows. Visual approval remains pending.

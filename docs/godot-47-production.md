# Godot 4.7.2 production parity

Anubis already uses 4.7.2 stable Forward+ Vulkan. Pin Linux CI to the same stable release and official GitHub release SHA-256; the experimental raw capture extension remains independent until native ABI and pixel validation. Do not move the production renderer to 4.8 RC1. Existing native render results use 4.7.2; prior 4.4.1 software CI results are compatibility evidence only.

Next native comparisons: AreaLight3D broad soft portrait fill (not a substitute for the directional sun); SDFGI or baked indirect illumination versus current screen-space-only lighting; fog volumes with restrained density; physically measured camera exposure and depth of field; material transmission, fine normal maps and reflection probes. Preserve the 4K SDR Rec.709 delivery contract. HDR display support in 4.7 does not establish HDR movie capture; any HDR master needs a separately validated higher-bit-depth capture and color pipeline. Keep 4.7.2 current and verify every new feature against native evidence, not just a version label.

References: https://godotengine.org/releases/4.7/ and https://docs.godotengine.org/en/4.7/classes/class_arealight3d.html.

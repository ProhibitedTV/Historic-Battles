# Procedural material and original audio candidates

```powershell
python tools/material_candidates.py 009-teutoburg-forest --out D:\Historic-Battles\materials
python tools/sound_candidates.py 009-teutoburg-forest --out D:\Historic-Battles\sounds
```

Material generator makes tileable base color, roughness, normal and height maps from a deterministic periodic noise field. It is a soil starting point only, not a replacement for scan-quality PBR bark, fabric, metal or leaf litter. Sound generator creates original procedural wind and restrained tonal bed, not authentic field recordings or a composed orchestral score. Both produce checksummed candidate metadata. Review and catalog explicitly before using them. No implicit soundtrack promotion. Use approved sound_bed with the existing mixer.

# Source or make assets
Prefer existing legally reusable assets over redundant model generation. Sources are modern visual inputs, not archaeological evidence.
- ambientCG Ground053: forest soil, leaves and sand, surface photogrammetry. https://ambientcg.com/view?id=Ground053
- ambientCG Bark001: bark. https://ambientcg.com/view?id=Bark001
- Poly Haven forest_floor: alternative CC0 reference, not acquired. https://polyhaven.com/a/forest_floor
- MakeHuman/MPFB core assets: CC0 base mesh, morphs and skins; code is separately licensed. https://www.makehumancommunity.org/about/license.html . Prefer existing installed MPFB or reviewed local compatible base human rig. No new installation or download implicit. Third-party assets require their own rights review.
Run `python tools/source_materials.py --out <output>` for a plan; add --download for the two 1K PNG scan archives. Archive and extracted maps are hashed, only exact named entries are read, no arbitrary ZIP extraction, cached sources verified. Separate acquisition CI retains original bytes and normalized candidate map names. No production approval or historical authenticity implied. The forest-ground candidate is compatible with survey_cinematic.py --soil. Bark UV integration is outstanding.

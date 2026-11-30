# Kalkriese landscape evidence and terrain workflow

The 9 CE episode now prioritizes survey-based geography over the generic woodland study. The present-day terrain is not identical to the ancient surface. Kalkriese is an important Roman conflict site associated with the Varian disaster, but interpretation and attribution remain active research.

## Evidence layers

- Modern bare-earth reference: LGLN DGM1, 1 m sample spacing, float32 COG, EPSG:25832, vertical CRS EPSG:7837 per provider metadata. Native grid is preserved; 1 Godot unit = 1 metre.
- Ancient landscape: use published geoarchaeological evidence, including the 2025 Oberesch study (DOI 10.1002/gea.22031). Later agricultural soils, erosion and sedimentation changed ground levels. Do not subtract a uniform guessed thickness across the region.
- Ecology: mixed woodland, sandy ground, wetlands and cultivated areas. Do not automatically cover the entire model in trees. Historical vegetation boundaries are uncertain; use reviewed ecological layers, not modern satellite imagery as ancient vegetation.
- Archaeological structures: disputed interpretations remain labeled; no speculative features baked into survey elevations.
- No claim of exact ancient ground surface, exact battle extent or movements.

## Acquisition

Official DGM1 catalog: https://dgm.stac.lgln.niedersachsen.de/ (or QGIS STAC API Browser). Download the required modern bare-earth GeoTIFF tiles for the Kalkriese regional landscape, not DOM1 surface models. Preserve original file bytes and metadata including date of data access. CC BY 4.0, attribution LGLN (year of data access), note changes. Confirm actual data license and metadata when downloading.

Sources:
- https://onlinelibrary.wiley.com/doi/full/10.1002/gea.22031
- https://www.academia.edu/91681316/The_Ancient_Conflict_Landscape_of_Kalkriese_Varian_Disaster_9_CE_New_Insights_into_the_Course_of_the_Battle_and_the_Post_Battle_Processes
- https://dgm.stac.lgln.niedersachsen.de/
- https://www.lgln.niedersachsen.de/AGNB/-97401.html

## Local import

Install rasterio and numpy in an isolated GIS Python environment; no GPU or AI model needed. Place official tiles outside Git. Example, replace paths and year:
```powershell
python -m pip install rasterio numpy
python tools/terrain.py 009-teutoburg-forest --input D:\Survey\tile-a.tif D:\Survey\tile-b.tif --out D:\Historic-Battles\terrain-modern --year 2026
```
Use --stride 4 for a coarse overview mesh and native stride 1 for close ground detail, with separate versioned outputs. No invented elevation, resampling, smoothing or scale exaggeration. Missing cells and inconsistent overlaps are rejected. Shared tile edges preserve matching vertices/normals. Export records original grid extent, axis mapping, elevation origin, hashes, source and licensing; do not mix exports with different origins without converting coordinates. Maximum 25 million input cells per mosaic. Keep raw and corrected versions separate.

For a historical hypothesis, provide a separately reviewed, georeferenced signed correction raster on the exact modern sample grid plus a JSON evidence record with status=reviewed, reviewer, source, method, uncertainty and correction_sha256. Zero correction is a declared assumption, not evidence. No correction has been created or approved here.

The reusable engine/survey_terrain.gd component loads catalogued OBJ meshes with an explicit reviewed material. Generated terrain remains candidate-only until native import, orientation, seam, scale and visual checks plus historical review pass. Existing woodland-study.tscn is retained as technical fixture, not used as survey evidence. No actual DGM tiles have been downloaded or inspected yet.

## Explicit catalog acquisition command

The official service advertises GET /search and collection dgm1. The following initial rectangle is an editorial survey window around the modern Kalkriese locality, not a claimed battle boundary. Expand or subdivide after inspecting the returned coverage. List first; add --download only when ready. Individual source tile URLs, identifiers and hashes are saved locally.

```powershell
python tools/acquire_terrain.py 009-teutoburg-forest --bbox 8.10 52.39 8.15 52.43 --out D:\Survey
# Explicit acquisition:
python tools/acquire_terrain.py 009-teutoburg-forest --bbox 8.10 52.39 8.15 52.43 --out D:\Survey --download
```

Live catalog root verified; item search and actual downloads have not been executed successfully in this environment. The CLI validates TIFF metadata and checksums, but actual service asset shape still requires native testing. Choose a complete rectangular subset of the returned tiles for each mosaic, retaining one common coordinate frame for adjacent exports. The --year argument on terrain.py means year of data access, per provider attribution guidance; actual survey dates are preserved separately in the acquisition ledger.

## Native import and regional coordinates
Use --bounds WEST SOUTH EAST NORTH in EPSG:25832 metres to crop without resampling; use --local-origin EASTING NORTHING HEIGHT consistently across multiple exports. Native CI imports two neighboring synthetic OBJ tiles and validates dimensions, vertical extent, shared edge and normals. Synthetic fixtures never establish Kalkriese geometry. Official collection extent and license verified at https://dgm.stac.lgln.niedersachsen.de/collections/dgm1.

The separate Official survey acquisition workflow requests one official tile and retains original bytes, acquisition ledger, hillshade, elevation statistics and a coarse 8 m overview mesh. It is independent of deterministic offline fixture CI. The selected tile is a regional sample, not an asserted battle location. For actual terrain use --acquisition <acquisition.json> to bind source hashes and metadata; otherwise the importer labels input provenance unverified.

## Accepted real survey reference and cinematic candidate
Official workflow run 46526208038 successfully downloaded and inspected dgm1_32_438_5804_1_ni_2017 (survey date 2017-03-15, EPSG:25832, extent [438000,5804000,439000,5805000], 1,000,000 native cells, elevation 94.309–154.334 m). SHA-256 e3abd7c03951a9a9974a1a16397e1e2a78630de47703136125b37d364e9ee8fe. Future CI rejects changes to these bytes. This regional tile is a technical sample, not an assertion of battlefield boundaries or positions. Source and attribution in the acquisition ledger.

The survey mesh exporter also emits the native float32 elevation grid with a checksum. The Godot survey_surface component interpolates exactly within the native mesh triangles, rejects outside-grid positions, and supports slope-aware placement. The survey study uses an authored camera 8 m above the sampled terrain and can accept reviewed vegetation meshes plus an explicit ecological mask. Mask density and slope threshold are artist controls, not historic vegetation findings. No mask or reviewed vegetation is included in the real-terrain technical fixture. The official workflow now renders a 129×129-sample crop at native spacing; output is a modern bare-earth study, not historical cinematography. Separate ancient-surface research remains required (https://onlinelibrary.wiley.com/doi/full/10.1002/gea.22031).

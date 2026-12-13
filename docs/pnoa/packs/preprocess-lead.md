<!-- GENERATED from agents/policy/agent_policy.json by scripts/agents/gen_agents.py. Do not edit; change the policy and regenerate. -->
<!-- view-sources: {"docs/pnoa/SPEC.md": "1b9d92658085562d78da4a79e32a8e355985e318162efc896169786eebbbd463", "docs/pnoa/decisions-ledger.yaml": "3dfc98317f180bdd3553c5e50180aa5a83e858f031141d117684f4ea6a89135e"} -->
# Pack for `preprocess-lead`

> Generated view, not normative. If it disagrees with its source, the source wins: say so in your report. If this view is missing or reported STALE, read sections 5, 7, 8, 9, 11, 16, 17 of `docs/pnoa/SPEC.md` directly and say that you did.

## 5. Target deliverables and data contract

The preprocessing package must produce:

1.  **Classified LAZ tiles** retained with original classes and required
    point attributes.
2.  **Ground-only LAZ tiles** (class 2 where valid) for terrain
    processing/debugging.
3.  **DTM raster** at 0.5 m target resolution where source density and
    interpolation support it; 1.0 m fallback.
4.  **Canopy-height raster** at 1.0 m if a compatible DSM can be
    generated from the point cloud.
5.  **Ground-intensity raster** at 0.5--1.0 m, plus a
    point-count/support raster.
6.  **Tile index** for spatial lookup.
7.  **Manifest and processing metadata**.
8.  **Validation report** with pass/warning/fail status.

Do not fabricate detail by upsampling coarse elevation data. If 0.5 m
output is unsupported by actual observations, produce 1.0 m or the best
defensible resolution and record the reason.

### 5.1 Recommended output layout

Keep raw and processed data outside the Git repository. The root must be
configurable.

``` text
cordoba_pnoa/
  raw/
    laz/
    elevation/
    orthophoto/
  processed/
    pointcloud/
      classified/
      ground/
      index.json
    terrain/
      dtm_050cm.tif
      dtm_100cm.tif
      dsm_100cm.tif
      chm_100cm.tif
    intensity/
      ground_intensity_050cm.tif
      ground_count_050cm.tif
    metadata/
      manifest.json
      tiles.geojson
      processing.json
      validation_report.json
  logs/
```

Only create products that can be supported by the inputs. For example,
do not create a CHM unless the DSM and DTM are valid and aligned.

### 5.2 Raster requirements

For each raster, record and validate:

-   CRS.
-   Transform/georeferencing.
-   Pixel size.
-   Width and height.
-   Bounds.
-   Data type.
-   NoData value.
-   Compression and tiling.
-   Vertical reference.
-   Source tiles and processing parameters.

Recommended: - DTM/DSM/CHM: Float32 GeoTIFF, tiled and compressed;
create COG if the installed GDAL tooling supports it. - Intensity:
Float32 or an appropriate native-preserving type, with documented
scaling. - Ground count: UInt16/UInt32 as appropriate. - NoData: use a
consistent explicit value (e.g. -9999 for float rasters), never conflate
zero elevation/intensity with NoData.

## 7. Preprocessing project structure

Prefer a separate preprocessing package or scripts directory, without
introducing heavy PDAL/GDAL dependencies into ACRMapGenerator's normal
runtime unless the project already requires them.

Suggested layout (adapt to repository conventions):

``` text
scripts/pnoa/
  README.md
  config.example.yaml
  inspect_laz.py
  download_manifest.py
  preprocess_lidar.py
  generate_dtm.py
  generate_dsm.py
  generate_canopy.py
  generate_intensity.py
  build_tile_index.py
  validate_dataset.py

tests/pnoa/
  fixtures/
  test_inspect_laz.py
  test_preprocess_lidar.py
  test_generate_dtm.py
  test_raster_metadata.py
  test_tile_index.py
```

If the repository prefers a separate package, use
e.g. `tools/pnoa_preprocessor/`. Do not duplicate code between scripts;
implement reusable functions in a package and keep scripts as thin CLIs.

## 8. Python dependencies

Use existing project dependencies where practical. Keep
preprocessing-only dependencies isolated.

Suggested libraries:

-   `laspy` + `lazrs`: LAS/LAZ reading and writing.
-   `numpy`: numeric arrays.
-   `rasterio`: raster read/write and windowed access.
-   `pyproj`: CRS transformations.
-   `scipy`: interpolation/spatial operations where needed.
-   `shapely`: route buffers and geometry.
-   `geopandas`: optional tile index/GeoJSON support.
-   `pdal`: optional/strongly recommended for robust point-cloud
    pipelines and rasterisation.
-   `GDAL`: raster utilities and COG creation, preferably via
    conda-forge if binary installation is difficult.

Do not add all dependencies to the core application if only the
preprocessing scripts need them. Pin or constrain tested versions and
document the supported installation method. Avoid requiring both PDAL
and custom implementations for the same operation without a clear
reason.

## 9. Preprocessing modules and behaviour

### 9.1 `inspect_laz.py`

Implement a CLI and reusable inspection function.

Inputs: - One LAZ file or a directory/glob of LAZ files.

Outputs: - JSON report per file and combined summary.

Inspect: - LAS version and point format. - Header bounds, scales,
offsets and point count. - CRS/VLR/EVLR information. - Classification
histogram. - Return-number histogram. - Intensity min/max and
quantiles. - RGB/NIR dimensions if present. - GPS time presence. -
Approximate density using point count divided by XY extent (label this
as an estimate; avoid misleading edge effects). - Duplicate/invalid
coordinate checks where feasible.

The inspection must not modify input files.

### 9.2 `download_manifest.py`

This module may assist with downloading, but the first milestone can
accept manually downloaded CNIG tiles.

Requirements: - Never scrape or bypass access controls. - Use only
official/public download endpoints or user-provided URLs. - Support
resumable downloads if the endpoint permits. - Verify file size and
checksum when available. - Write a source manifest. - Never overwrite a
file with a different checksum without confirmation. - If CNIG's
catalogue requires interactive tile selection or terms acceptance,
document the manual download procedure instead of implementing brittle
scraping.

### 9.3 `preprocess_lidar.py`

Requirements: - Preserve original LAZ files unchanged. - Create derived
files in a separate output directory. - Preserve all relevant attributes
and classification in the classified derivative. - Create ground-only
derivatives using valid ground classification (typically ASPRS class 2;
verify actual source semantics). - Optionally create vegetation/building
subsets for downstream use. - Reproject only when needed. - Preserve
source Z and document any vertical transformation. - Spatially clip to
the pilot route plus configurable buffer, but retain full source tiles
or a reproducible reference to them. - Write per-output metadata and
checksums.

Do not reclassify the source cloud silently. If classification
correction is required, make it an explicit optional processing stage
with separate outputs and logs.

### 9.4 `generate_dtm.py`

Inputs: - Ground-classified points, or an official PNOA MDT product if
chosen as the DTM source. - Target extent and resolution. -
Interpolation configuration.

Requirements: - Prefer official PNOA MDT where its coverage, resolution,
vertical reference and quality meet requirements. - Otherwise derive
terrain from valid ground returns. - Evaluate TIN/linear interpolation
versus IDW; choose based on measured results, not assumption. - Avoid
bridging large data gaps or extrapolating across water/voids without
explicit policy. - Preserve NoData masks. - Support tiled/windowed
processing to avoid loading province-scale clouds into memory. - Use a
buffer around processing extents to avoid edge artefacts. - Produce 0.5
m only where source density supports it; otherwise produce 1.0 m or
coarser defensible resolution. - Record algorithm, parameters, source
tile IDs and software versions.

Do not treat an IDW raster as equivalent to a breakline-preserving
terrain model. Evaluate road cuts, embankments, ditches and sharp slopes
for smoothing artefacts.

### 9.5 `generate_dsm.py` and `generate_canopy.py`

If required by ACR's current canopy provider:

-   Generate a surface model from suitable first/maximum returns or a
    documented DSM source.
-   Align DSM and DTM exactly (same CRS, transform, resolution,
    dimensions and NoData mask).
-   Compute `CHM = DSM - DTM`.
-   Clamp or flag implausible negative/positive values according to a
    documented QA policy; do not silently hide anomalies.
-   Preserve buildings and trees in source data where downstream
    processing requires them.
-   Do not label DSM-minus-DTM as a tree-only canopy model: it includes
    buildings and other above-ground objects unless separately
    classified/masked.

If ACR only needs vegetation height, use appropriate vegetation classes
and/or mask buildings.

### 9.6 `generate_intensity.py`

Requirements: - Use ground-classified returns for the ground-intensity
product, unless the existing ACR algorithm specifies another filter. -
Preserve raw intensity values and document sensor/source limitations. -
Generate mean intensity and a separate valid-point count/support
raster. - Support 0.5 m and 1.0 m cells; select resolution based on
actual point support. - Define empty-cell NoData. - Do not assume
intensity is radiometrically calibrated or universally distinguishes
asphalt from soil. - Compare intensity distributions on known road and
non-road samples before relying on intensity for road extraction. - Keep
point-cloud-based sampling available as ACR's existing algorithm may
require actual observations.

### 9.7 `build_tile_index.py`

Build a spatial index of LAZ tiles.

Each record must include: - Stable tile ID. - Relative path. - Bounds in
target CRS. - Source CRS. - Point count. - Class histogram (if
available). - Acquisition/source metadata. - Checksum. - Vertical
reference status.

The index must support fast selection of all tiles intersecting a route
bounding box plus buffer. Use GeoJSON, GeoPackage, SQLite/RTree or the
repository's existing index format. Prefer existing project conventions.

### 9.8 `validate_dataset.py`

Produce machine-readable and human-readable reports.

Validate: - All expected files exist and are readable. - CRS and
georeferencing are valid. - Raster bounds/resolution align. - DTM has
plausible elevations and no unexpected voids. - LAZ tiles have expected
attributes/classes. - Tile index bounds match file headers. - Tile seams
have no unexplained large discontinuities. - Vertical reference is known
or explicitly flagged. - Output manifest references all inputs and
outputs. - Checksums match. - No output is silently derived from a
fallback source.

Return non-zero exit code on hard failures. Warnings must be
distinguishable from failures.

## 11. Configuration

Use a YAML or TOML configuration file. Example:

``` yaml
dataset:
  name: cordoba_pnoa_pilot
  root: /data/cordoba_pnoa
  horizontal_crs: EPSG:25830
  vertical_reference_status: verify
  source_product: PNOA_LIDAR_THIRD_COVERAGE

processing:
  target_dtm_resolution_m: 0.5
  fallback_dtm_resolution_m: 1.0
  canopy_resolution_m: 1.0
  intensity_resolution_m: 0.5
  ground_class_codes: [2]
  preserve_original_laz: true
  create_ground_laz: true
  create_classified_laz: true
  create_intensity_count_raster: true
  raster_format: GTiff
  create_cog: true

pilot:
  route_file: ./pilot/cordoba_stage.geojson
  corridor_buffer_m: 60
  tile_buffer_m: 100

validation:
  require_known_vertical_reference: true
  fail_on_missing_crs: true
  fail_on_raster_misalignment: true
```

These are defaults, not hard-coded assumptions. The agent must reconcile
corridor/buffer parameters with actual ACRMapGenerator settings and
avoid duplicating conflicting configuration.

## 16. Performance and storage

-   Process in spatial tiles/windows; do not load province-scale
    LAZ/raster data into RAM.
-   Use COG or tiled GeoTIFF for windowed raster access.
-   Use LAZ for point-cloud storage.
-   Cache decompressed/query results where appropriate.
-   Avoid duplicate processing of overlapping tiles.
-   Make processing idempotent: unchanged inputs/configuration should
    reuse valid outputs.
-   Use checksums and configuration fingerprints to invalidate stale
    outputs.
-   Log processing duration, memory-intensive stages and output sizes.
-   Keep raw source files immutable.

## 17. Error handling and observability

Every CLI command must: - Validate arguments and input paths. - Emit
clear actionable errors. - Log input/output files and key processing
parameters. - Return non-zero exit status on hard failure. - Distinguish
warnings from failures. - Avoid silently continuing after CRS, vertical
datum or missing-data errors.

Common error messages should identify: - Missing source tile. -
Unsupported LAS point format. - Missing classification field. - Missing
intensity/return fields. - Unknown or incompatible CRS. - Unknown
vertical reference. - Raster grid mismatch. - Insufficient ground-point
support. - No tile intersecting requested route. - Incomplete
manifest/checksum.

## Binding decisions for your role

| Id | Decision | Check | Status | Source |
| --- | --- | --- | --- | --- |
| D-0026 | Pilot route accepted as a pilot exception to the 5-10 km spec target: "SS 4+7 Espiel, Rally Sierra Morena 2026", 4.82 km, along N-502a and N-432A, ACR scenario `espiel_ss4`, working CRS EPSG:25830. Route geometry source: GPX export from Rally-Maps.com (RallyToGPX). Human explicitly accepts the <5 km length as a pilot exception. Vertical datum UNCONFIRMED; tile IDs, CRS verification and licence remain UNCONFIRMED. | tests/pnoa/test_inspect.py::test_route_coverage_inside_tiles, tests/pnoa/test_inspect.py::test_single_tile_report | active | Human gate decision, 2026-12-08 (Phase 0 closure); route geometry: Rally-Maps.com / RallyToGPX GPX export. |
| D-0028 | Reorder Phase 1/Phase 2 (human approval, 2026-12-08): /source-check inactive-path constraint — Phase 1 inspection (`bash scripts/agents/run_pnoa.sh inspect`) needs `tools/pnoa_preprocessor`, which does not exist yet (implementation-map.md Phase 2: package MISSING, recon-notes.md :329). Therefore the first rows of Phase 2 are pulled forward ahead of the Phase 1 inspection and the Phase 1 gate: (a) preprocess-lead creates the package skeleton (tools/pnoa_preprocessor/pyproject.toml, src/pnoa_preprocessor/{__init__,config,cli}.py, config.example.yaml, thin scripts/pnoa/*.py); (b) laz-specialist writes tools/pnoa_preprocessor/src/pnoa_preprocessor/inspect.py; (c) test-specialist writes tests/pnoa/**. Only after the human downloads the T-03 tiles into raw/laz/ and runs `setup_data_root.sh --freeze-raw` are these run: `run_pnoa.sh inspect` on the raw tiles -> T-08 summary -> T-09 definitive geodesy ADR -> Phase 1 gate. The full Phase 2 preprocessor (DTM/DSM/CHM/intensity/manifest) still follows the Phase 1 gate; this reordering only pulls skeleton + inspect + its tests forward. A PRELIMINARY geodesy ADR (official documentation only, non-binding, vertical remains UNCONFIRMED) is allowed before download. Context: route file is pilot/espiel_ss4.route.geojson (not the spec sample pilot/cordoba_stage.geojson); tile_buffer_m=100, corridor_buffer_m=60 (SPEC 11). Sprint order: T-05/T-06/T-07 before T-08; T-09 before the Phase 1 gate. | pending | pending_check | Human gate approval, 2026-12-08 (T-11 row in sprint-current.md, spec-keeper / pnoa-director); implementation-map.md Phase 2 (tools/pnoa_preprocessor package MISSING today, recon-notes.md :329); sprint-current.md rows T-05, T-06, T-07, T-08, T-09 (status todo); SPEC 11 (SPEC.md:562-565: corridor_buffer_m=60, tile_buffer_m=100, pilot route_file ./pilot/cordoba_stage.geojson — the human-approved file is pilot/espiel_ss4.route.geojson); scripts/agents/setup_data_root.sh:5,16 (--freeze-raw); .opencode/commands/source-check.md:8 (download tiles into raw/laz/, then freeze). |
| D-0031 | Pilot source product: PNOA LiDAR 3rd coverage, Andalucia 2024, NPC02 classified point cloud, huso 30, 1x1 km tiles, LAZ 1.4 PDRF8. Nine tiles covering the route plus 100 m buffer: PNOA_2024_AND_322-4228_H30_NPC02.LAZ, 322-4229, 322-4230, 323-4228, 323-4229, 323-4230, 324-4228, 324-4229, 324-4230. Total 79,643,751 points (per tile 8,843,800 / 8,947,464 / 9,575,536 / 7,536,317 / 8,576,347 / 9,616,005 / 6,807,011 / 10,131,735 / 9,609,536 in table order). Class 2 (ground) present in all 9 tiles. Density 6.807025-10.131755 pts/m2, all tiles >= 5 pts/m2. Intensity, RGB, NIR and GPS time present on every tile. Union bounds EPSG:25830: E 322000.0-324999.999, N 4227000.0-4229999.999, Z 466.567-778.704. Original LAZ immutable; derived data goes to processed/ under the data root with checksums and provenance (SPEC 3.2, 9.3, 16; D-0012). | tests/pnoa/test_inspect.py::test_single_tile_report, tests/pnoa/test_inspect.py::test_multiple_tiles_union_bounds | active | docs/pnoa/research/sources/inspection.md (T-08; `bash scripts/agents/run_pnoa.sh inspect`, exit code 0; per-tile table and Aggregate), consistent with docs/pnoa/research/geodesy/adr.md scope (T-09) and the sprint-current.md Phase 1 human-download record (9 raw tiles frozen with SHA256SUMS). |
| D-0032 | Horizontal reference: EPSG:25830 (ETRS89 / UTM 30N), verified header-confirmed on all 9 tiles (`crs: EPSG:25830`, `crs_source: header`; distinct [EPSG:25830], agree: true, missing_or_unknown none). No reprojection required. Vertical reference: not encoded in-file — T-08 reports no vertical CRS, no compound CRS and no header WKT vertical component on any tile; EPSG:25830 is horizontal-only and is not used to infer the vertical datum (SPEC 4.2). Vertical datum established by the governing product specification, not inferred: orthometric heights (cotas ortometricas), geoid EGM2008-REDNAP (Adaptacion del geoide mundial EGM08 a Espana) per IGN/CNIG Especificaciones Tecnicas de la clasificacion datos LiDAR 3a cobertura v260320 (20/03/2026) sections 1.c-1.d, corroborated by the PNOA-LiDAR specs table (orthometric heights, geoide de referencia EGM08), the CNIG 3rd-coverage download page (alturas ortometricas) and REDIAM Andalucia (altitudes ortometricas). Vertical reference status: verified (spec-established for this NPC02 product); the dataset is NOT production-blocked by vertical-reference unknown. Caveats explicit: no vertical CRS VLR/WKT in the LAZ headers, no per-tile geoid grid artifact bundled in the download, no independent Z-vs-benchmark measurement yet — benchmark consistency check against a trusted benchmark remains pending per SPEC 4.2/15 (SPEC 15); PNOA Z values are preserved as orthometric metres and no geoid/ellipsoid transform is applied. | tests/pnoa/test_inspect.py::test_single_tile_report (per-tile header CRS EPSG:25830; aggregate confirmed/agree); vertical benchmark check not yet runnable | pending_check | docs/pnoa/research/geodesy/adr.md (T-09, definitive; sections 1-3 incl. gate sentence; citations carried from the ADR: IGN/CNIG classification spec v260320 sections 1.c-1.d http://pnoa.ign.es/resources/archivos/EspTec/Especificaciones_tecnicas_clasificacion-LID3.pdf; PNOA-LiDAR specs table https://pnoa.ign.es/pnoa-lidar/especificaciones-tecnicas; CNIG download page https://pnoa.ign.es/pnoa-lidar/productos-a-descarga; accessed 2026-12-09 per ADR), with file-level evidence from docs/pnoa/research/sources/inspection.md (Vertical reference). |
| D-0033 | Route coverage: route geometry pilot/espiel_ss4.route.geojson is EPSG:4326 (lon/lat); reprojected with pyproj to the tile CRS EPSG:25830 (working CRS, SPEC 11/SPEC 19). tile_buffer_m = 100 m (config default, SPEC 11). Route bbox EPSG:25830: E 322664.413-324751.980, N 4228047.772-4229358.492 m. Buffered bbox (100 m): E 322564.413-324851.980, N 4227947.772-4229458.492 m. Tile union bounds EPSG:25830: E 322000.0-324999.999, N 4227000.0-4229999.999 m — the buffered route bbox lies inside the 9-tile union. Intersecting tiles: 9 — all downloaded LAZ (easting tiles 322/323/324 x northing tiles 4228/4229/4230). Verdict: covered = true, gaps_m {west: 0, south: 0, east: 0, north: 0}. Caveat: axis-aligned bbox containment over the 1 km tile grid; does not prove per-point coverage. | tests/pnoa/test_inspect.py::test_route_coverage_inside_tiles | active | docs/pnoa/research/sources/inspection.md (T-08b route coverage; `bash scripts/agents/run_pnoa.sh inspect --route pilot/espiel_ss4.route.geojson`, exit code 0; Route coverage section), plus the T-08b run log. |
| D-0034 | Target resolution policy (SPEC 11 config block; SPEC 5): DTM 0.5 m target resolution with 1.0 m fallback; canopy-height raster 1.0 m (only if a compatible DSM can be generated from the point cloud); ground-intensity raster 0.5 m (0.5-1.0 m supported; select from source observations), plus point-count/support raster and tile index. Ground class codes: [2]. Do not fabricate detail by upsampling and never silently substitute a coarser dataset: if 0.5 m output is unsupported by actual observations, produce 1.0 m or the best defensible resolution and record the reason. Original LAZ inputs immutable; derived rasters go to processed/ under the data root. | pending | pending_check | docs/pnoa/SPEC.md section 11 (SPEC.md:549-555: target_dtm_resolution_m 0.5, fallback_dtm_resolution_m 1.0, canopy_resolution_m 1.0, intensity_resolution_m 0.5, ground_class_codes [2]) and SPEC 5 (SPEC.md:159-171: DTM 0.5 m target / 1.0 m fallback, canopy 1.0 m, intensity 0.5-1.0 m, no upsampling). |
| D-0039 | Supersedes D-0037 and restates it unchanged: D-0038 completed D-0037 but carries check 'pending' itself, so effective_ledger makes D-0037 active with check 'pending', which is not a known check (check_policy.py E_LEDGER: D-0037 active check 'pending' is not a known check). D-0037 and D-0038 are append-only and cannot be edited. D-0037's content (ACRMapGenerator v0.7.0 provider contract facts: registry.py:26, 94-97, 149-151, 160-165; scenery.py:36-41, 70-78; pipeline.py:439-458; pointcloud.py:109-115; laz.py:39, 113-144, 147-172; copc.py:50-57) remains valid and is restated unchanged here. The check cannot be a pytest node id yet: tests/pnoa does not exist and the laz-specialist cordoba_pnoa.py implementation (full Points, SourceInfo.classes/density) is still open, so the check stays pending pending that task. | pending | pending_check | T-19c correction: check_policy.py E_LEDGER on D-0037; scripts/agents/check_policy.py effective_ledger propagates the completing entry's check onto the completed decision. D-0037 and D-0038 remain unedited per the append-only rule (R12). |
| D-0040 | DTM real run (T-21): interpolation = linear (scipy.interpolate.LinearNDInterpolator), chosen on measured held-out comparison per SPEC 9.4: RMSE linear 0.5384 m vs IDW 0.6939 m; MAE 0.2497 m, bias 0.0012 m, max abs err 23.23 m; n=20,048 test points, 100,285 ground points, seed 0, holdout 0.2. Resolution = 1.0 m fallback per D-0034 density rule: class-2 density 3.29-4.69 pts/m2 over 9 tiles; only 2 of 9 tiles (323-4230: 4.14, 324-4230: 4.69) reach >=4.0 pts/m2 for 0.5 m, 7 below -> 1.0 m, no upsampling. Output processed/terrain/dtm.tif: linear, 1.0 m, 3000x3000, EPSG:25830, 9,000,000 cells, 0 NoData. Vertical reference verified (orthometric EGM2008-REDNAP, D-0032). Applies to T-21 and T-22 (manifest). | tests/pnoa/test_dtm.py::test_choose_resolution_mixed_tiles_use_conservative_fallback, tests/pnoa/test_dtm.py::test_compare_methods_measures_idw_and_linear_on_slope, tests/pnoa/test_dtm.py::test_run_writes_sidecar_with_decision_and_vertical_reference | active | T-21 real DTM run, data root /home/simulador/data/cordoba_pnoa (dtm.tif and sidecar not readable from repo); docs/pnoa/verify/verify-2026-12-12-T-21.md:33-36; SPEC 9.4 (SPEC.md:379-395), SPEC 11 (SPEC.md:549-554); D-0031, D-0032, D-0034; seed/holdout defaults tools/pnoa_preprocessor/src/pnoa_preprocessor/dtm.py:41-42. |
| D-0041 | DTM acceptance and Phase 2 gate (T-15): DTM (linear, 1.0 m, EPSG:25830, orthometric EGM2008-REDNAP, Z preserved, no transform; D-0040) ACCEPTED FOR PILOT with documented limitations, NOT for production. Acceptance thresholds (justified by PNOA 2nd/3rd coverage accuracy): |bias| <= 0.30 m, RMSE <= 0.40 m, p95 |diff| <= 0.60 m, max |diff| <= 1.20 m (or every exceedance traceable to a documented cause), seam mean jump <= 0.20 m and no single seam jump > 1.20 m unexplained; vertical reference must remain verified. Observed DTM vs MDT02: bias +0.306 m, RMSE 0.370 m, p95 0.609 m, max 7.87 m; the 10 worst points are construction/earthwork (one 357 px raised fill/platform cluster, x 323175-323197, y 4228886-4228911, class-6 building points present), not seams (none on a 512/tile boundary) or vegetation. Production stays blocked until the 10 worst points and the MDT02 header/realization are investigated. Phase 2 gate (proposal): DTM accepted for pilot, providers T-30/T-31 may proceed, production still blocked pending T-15 Z benchmark completion (vertex 88051 Pino is not usable as ground control: alt_orto 774.315 m is the base of the pillar on a base block, not terrain; MDT02 realization unconfirmed). T-15 remains in progress until geodesy-specialist confirms or refutes the +0.306 m bias. Vertex 88051 Pino supports the orthometric realization (alt_elip - alt_orto = 828.863 - 774.315 = 54.548 m ~ EGM2008-REDNAP). vertical_reference_status remains verified (D-0032). | pending | pending_check | docs/pnoa/research/geodesy/vertex-088051-pino.md (T-15 part 2: inputs §0 lines 7-12, vertex check lines 27-29, bias lines 33-39, acceptance decision/thresholds lines 41-71, vertical status lines 73-75); docs/pnoa/research/geodesy/t15-part4-worst-points.md (T-15 part 4: worst-points table lines 36-47, classification line 51, seam check lines 53-57); T-15b real run comparison_report_union.json (bias +0.306, RMSE 0.370, p95 0.609, max 7.87 m) as reported in the T-15b row of docs/pnoa/sprint-current.md; D-0032, D-0040. |

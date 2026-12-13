<!-- GENERATED from agents/policy/agent_policy.json by scripts/agents/gen_agents.py. Do not edit; change the policy and regenerate. -->
<!-- view-sources: {"docs/pnoa/SPEC.md": "1b9d92658085562d78da4a79e32a8e355985e318162efc896169786eebbbd463", "docs/pnoa/decisions-ledger.yaml": "3dfc98317f180bdd3553c5e50180aa5a83e858f031141d117684f4ea6a89135e"} -->
# Pack for `raster-specialist`

> Generated view, not normative. If it disagrees with its source, the source wins: say so in your report. If this view is missing or reported STALE, read sections 4.2, 4.3, 5, 9.4, 9.5, 9.6, 16 of `docs/pnoa/SPEC.md` directly and say that you did.

### 4.2 Vertical reference

Vertical handling is a release-blocking concern.

-   Read the source vertical CRS/datum from metadata where available.
-   Determine whether heights are ellipsoidal or orthometric and
    identify the geoid model/datum if specified.
-   Do not assume that assigning EPSG:25830 transforms heights.
-   Do not apply a vertical offset without authoritative evidence.
-   Preserve original Z values in original source files.
-   If a vertical transformation is required, document the operation,
    grid files, software and resulting vertical reference.
-   Ensure all rasters and point clouds consumed together by ACR use a
    consistent vertical reference.
-   Record vertical reference and transformation details in every output
    manifest.

If vertical datum cannot be established, mark the data as
`vertical_reference_status: "unknown"` and prevent it being treated as
production-ready. A pilot may proceed only with an explicit warning and
a documented comparison against a trusted benchmark.

### 4.3 Units

-   Horizontal coordinates: metres.
-   Elevation: metres.
-   Raster pixel size: metres.
-   Intensity: preserve native numeric values; do not assume calibrated
    reflectance.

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

## Binding decisions for your role

| Id | Decision | Check | Status | Source |
| --- | --- | --- | --- | --- |
| D-0034 | Target resolution policy (SPEC 11 config block; SPEC 5): DTM 0.5 m target resolution with 1.0 m fallback; canopy-height raster 1.0 m (only if a compatible DSM can be generated from the point cloud); ground-intensity raster 0.5 m (0.5-1.0 m supported; select from source observations), plus point-count/support raster and tile index. Ground class codes: [2]. Do not fabricate detail by upsampling and never silently substitute a coarser dataset: if 0.5 m output is unsupported by actual observations, produce 1.0 m or the best defensible resolution and record the reason. Original LAZ inputs immutable; derived rasters go to processed/ under the data root. | pending | pending_check | docs/pnoa/SPEC.md section 11 (SPEC.md:549-555: target_dtm_resolution_m 0.5, fallback_dtm_resolution_m 1.0, canopy_resolution_m 1.0, intensity_resolution_m 0.5, ground_class_codes [2]) and SPEC 5 (SPEC.md:159-171: DTM 0.5 m target / 1.0 m fallback, canopy 1.0 m, intensity 0.5-1.0 m, no upsampling). |
| D-0040 | DTM real run (T-21): interpolation = linear (scipy.interpolate.LinearNDInterpolator), chosen on measured held-out comparison per SPEC 9.4: RMSE linear 0.5384 m vs IDW 0.6939 m; MAE 0.2497 m, bias 0.0012 m, max abs err 23.23 m; n=20,048 test points, 100,285 ground points, seed 0, holdout 0.2. Resolution = 1.0 m fallback per D-0034 density rule: class-2 density 3.29-4.69 pts/m2 over 9 tiles; only 2 of 9 tiles (323-4230: 4.14, 324-4230: 4.69) reach >=4.0 pts/m2 for 0.5 m, 7 below -> 1.0 m, no upsampling. Output processed/terrain/dtm.tif: linear, 1.0 m, 3000x3000, EPSG:25830, 9,000,000 cells, 0 NoData. Vertical reference verified (orthometric EGM2008-REDNAP, D-0032). Applies to T-21 and T-22 (manifest). | tests/pnoa/test_dtm.py::test_choose_resolution_mixed_tiles_use_conservative_fallback, tests/pnoa/test_dtm.py::test_compare_methods_measures_idw_and_linear_on_slope, tests/pnoa/test_dtm.py::test_run_writes_sidecar_with_decision_and_vertical_reference | active | T-21 real DTM run, data root /home/simulador/data/cordoba_pnoa (dtm.tif and sidecar not readable from repo); docs/pnoa/verify/verify-2026-12-12-T-21.md:33-36; SPEC 9.4 (SPEC.md:379-395), SPEC 11 (SPEC.md:549-554); D-0031, D-0032, D-0034; seed/holdout defaults tools/pnoa_preprocessor/src/pnoa_preprocessor/dtm.py:41-42. |
| D-0041 | DTM acceptance and Phase 2 gate (T-15): DTM (linear, 1.0 m, EPSG:25830, orthometric EGM2008-REDNAP, Z preserved, no transform; D-0040) ACCEPTED FOR PILOT with documented limitations, NOT for production. Acceptance thresholds (justified by PNOA 2nd/3rd coverage accuracy): |bias| <= 0.30 m, RMSE <= 0.40 m, p95 |diff| <= 0.60 m, max |diff| <= 1.20 m (or every exceedance traceable to a documented cause), seam mean jump <= 0.20 m and no single seam jump > 1.20 m unexplained; vertical reference must remain verified. Observed DTM vs MDT02: bias +0.306 m, RMSE 0.370 m, p95 0.609 m, max 7.87 m; the 10 worst points are construction/earthwork (one 357 px raised fill/platform cluster, x 323175-323197, y 4228886-4228911, class-6 building points present), not seams (none on a 512/tile boundary) or vegetation. Production stays blocked until the 10 worst points and the MDT02 header/realization are investigated. Phase 2 gate (proposal): DTM accepted for pilot, providers T-30/T-31 may proceed, production still blocked pending T-15 Z benchmark completion (vertex 88051 Pino is not usable as ground control: alt_orto 774.315 m is the base of the pillar on a base block, not terrain; MDT02 realization unconfirmed). T-15 remains in progress until geodesy-specialist confirms or refutes the +0.306 m bias. Vertex 88051 Pino supports the orthometric realization (alt_elip - alt_orto = 828.863 - 774.315 = 54.548 m ~ EGM2008-REDNAP). vertical_reference_status remains verified (D-0032). | pending | pending_check | docs/pnoa/research/geodesy/vertex-088051-pino.md (T-15 part 2: inputs §0 lines 7-12, vertex check lines 27-29, bias lines 33-39, acceptance decision/thresholds lines 41-71, vertical status lines 73-75); docs/pnoa/research/geodesy/t15-part4-worst-points.md (T-15 part 4: worst-points table lines 36-47, classification line 51, seam check lines 53-57); T-15b real run comparison_report_union.json (bias +0.306, RMSE 0.370, p95 0.609, max 7.87 m) as reported in the T-15b row of docs/pnoa/sprint-current.md; D-0032, D-0040. |

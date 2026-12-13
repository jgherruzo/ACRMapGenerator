<!-- GENERATED from agents/policy/agent_policy.json by scripts/agents/gen_agents.py. Do not edit; change the policy and regenerate. -->
<!-- view-sources: {"docs/pnoa/SPEC.md": "1b9d92658085562d78da4a79e32a8e355985e318162efc896169786eebbbd463", "docs/pnoa/decisions-ledger.yaml": "3dfc98317f180bdd3553c5e50180aa5a83e858f031141d117684f4ea6a89135e"} -->
# Pack for `geodesy-specialist`

> Generated view, not normative. If it disagrees with its source, the source wins: say so in your report. If this view is missing or reported STALE, read sections 3.2, 4, 5.2, 12, 15 of `docs/pnoa/SPEC.md` directly and say that you did.

### 3.2 Source metadata to capture

For every downloaded file, record:

-   Source institution and product name.
-   Original filename and download URL/page.
-   Download date (UTC).
-   Acquisition date/year, if supplied.
-   Coverage identifier/tile name.
-   Original CRS including horizontal and vertical CRS information where
    available.
-   LAS/LAZ version and point format.
-   Point count and bounding box.
-   Point density estimate.
-   Classification histogram.
-   Return-number information.
-   Intensity availability/range.
-   RGB/NIR availability.
-   Licence and attribution text.
-   File size and SHA-256 checksum.

## 4. Coordinate reference systems and units

### 4.1 Horizontal CRS

For Córdoba province, use **ETRS89 / UTM zone 30N (EPSG:25830)** as the
target horizontal CRS, subject to confirming the source CRS and the
existing ACRMapGenerator working CRS.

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

## 12. Manifest schema

Create `manifest.json` with at least:

``` json
{
  "dataset_id": "cordoba_pnoa_pilot",
  "region": "Cordoba, Andalusia, Spain",
  "horizontal_crs": "EPSG:25830",
  "vertical_reference": {
    "status": "verified",
    "description": "Populate from authoritative source metadata",
    "transformation": null
  },
  "sources": [
    {
      "file": "raw/laz/source_tile.laz",
      "product": "PNOA LiDAR",
      "coverage": "third",
      "source_url": "official download URL",
      "downloaded_at_utc": "ISO-8601",
      "acquisition_date": null,
      "sha256": "..."
    }
  ],
  "outputs": [
    {
      "file": "processed/terrain/dtm_050cm.tif",
      "product": "DTM",
      "resolution_m": 0.5,
      "horizontal_crs": "EPSG:25830",
      "vertical_reference_status": "verified",
      "sources": ["raw/laz/source_tile.laz"],
      "algorithm": "document exact algorithm and parameters",
      "sha256": "..."
    }
  ],
  "software": {
    "python": "...",
    "pdal": "...",
    "gdal": "...",
    "rasterio": "...",
    "laspy": "..."
  },
  "licence": {
    "name": "verify official product terms",
    "attribution": "IGN/CNIG - PNOA"
  }
}
```

The example values are placeholders. Never mark vertical reference or
licence as verified until checked.

## 15. Quality assurance and comparison

For the pilot, create a comparison report containing:

-   DTM min/max/mean and valid-pixel percentage.
-   Point density and class counts along the route.
-   Elevation profiles sampled along the OSM centreline.
-   Cross-sections at representative curves, crests, dips and
    embankments.
-   Difference raster against the previous terrain source, where
    aligned.
-   Tile seam inspection.
-   Road-surface extraction result visualisations.
-   A list of known limitations.

Do not use a generic numeric tolerance without considering the source
accuracy and vertical datum. Define acceptance thresholds after
confirming product specifications and checking representative
ground-control/reference locations.

## Binding decisions for your role

| Id | Decision | Check | Status | Source |
| --- | --- | --- | --- | --- |
| D-0028 | Reorder Phase 1/Phase 2 (human approval, 2026-12-08): /source-check inactive-path constraint — Phase 1 inspection (`bash scripts/agents/run_pnoa.sh inspect`) needs `tools/pnoa_preprocessor`, which does not exist yet (implementation-map.md Phase 2: package MISSING, recon-notes.md :329). Therefore the first rows of Phase 2 are pulled forward ahead of the Phase 1 inspection and the Phase 1 gate: (a) preprocess-lead creates the package skeleton (tools/pnoa_preprocessor/pyproject.toml, src/pnoa_preprocessor/{__init__,config,cli}.py, config.example.yaml, thin scripts/pnoa/*.py); (b) laz-specialist writes tools/pnoa_preprocessor/src/pnoa_preprocessor/inspect.py; (c) test-specialist writes tests/pnoa/**. Only after the human downloads the T-03 tiles into raw/laz/ and runs `setup_data_root.sh --freeze-raw` are these run: `run_pnoa.sh inspect` on the raw tiles -> T-08 summary -> T-09 definitive geodesy ADR -> Phase 1 gate. The full Phase 2 preprocessor (DTM/DSM/CHM/intensity/manifest) still follows the Phase 1 gate; this reordering only pulls skeleton + inspect + its tests forward. A PRELIMINARY geodesy ADR (official documentation only, non-binding, vertical remains UNCONFIRMED) is allowed before download. Context: route file is pilot/espiel_ss4.route.geojson (not the spec sample pilot/cordoba_stage.geojson); tile_buffer_m=100, corridor_buffer_m=60 (SPEC 11). Sprint order: T-05/T-06/T-07 before T-08; T-09 before the Phase 1 gate. | pending | pending_check | Human gate approval, 2026-12-08 (T-11 row in sprint-current.md, spec-keeper / pnoa-director); implementation-map.md Phase 2 (tools/pnoa_preprocessor package MISSING today, recon-notes.md :329); sprint-current.md rows T-05, T-06, T-07, T-08, T-09 (status todo); SPEC 11 (SPEC.md:562-565: corridor_buffer_m=60, tile_buffer_m=100, pilot route_file ./pilot/cordoba_stage.geojson — the human-approved file is pilot/espiel_ss4.route.geojson); scripts/agents/setup_data_root.sh:5,16 (--freeze-raw); .opencode/commands/source-check.md:8 (download tiles into raw/laz/, then freeze). |
| D-0032 | Horizontal reference: EPSG:25830 (ETRS89 / UTM 30N), verified header-confirmed on all 9 tiles (`crs: EPSG:25830`, `crs_source: header`; distinct [EPSG:25830], agree: true, missing_or_unknown none). No reprojection required. Vertical reference: not encoded in-file — T-08 reports no vertical CRS, no compound CRS and no header WKT vertical component on any tile; EPSG:25830 is horizontal-only and is not used to infer the vertical datum (SPEC 4.2). Vertical datum established by the governing product specification, not inferred: orthometric heights (cotas ortometricas), geoid EGM2008-REDNAP (Adaptacion del geoide mundial EGM08 a Espana) per IGN/CNIG Especificaciones Tecnicas de la clasificacion datos LiDAR 3a cobertura v260320 (20/03/2026) sections 1.c-1.d, corroborated by the PNOA-LiDAR specs table (orthometric heights, geoide de referencia EGM08), the CNIG 3rd-coverage download page (alturas ortometricas) and REDIAM Andalucia (altitudes ortometricas). Vertical reference status: verified (spec-established for this NPC02 product); the dataset is NOT production-blocked by vertical-reference unknown. Caveats explicit: no vertical CRS VLR/WKT in the LAZ headers, no per-tile geoid grid artifact bundled in the download, no independent Z-vs-benchmark measurement yet — benchmark consistency check against a trusted benchmark remains pending per SPEC 4.2/15 (SPEC 15); PNOA Z values are preserved as orthometric metres and no geoid/ellipsoid transform is applied. | tests/pnoa/test_inspect.py::test_single_tile_report (per-tile header CRS EPSG:25830; aggregate confirmed/agree); vertical benchmark check not yet runnable | pending_check | docs/pnoa/research/geodesy/adr.md (T-09, definitive; sections 1-3 incl. gate sentence; citations carried from the ADR: IGN/CNIG classification spec v260320 sections 1.c-1.d http://pnoa.ign.es/resources/archivos/EspTec/Especificaciones_tecnicas_clasificacion-LID3.pdf; PNOA-LiDAR specs table https://pnoa.ign.es/pnoa-lidar/especificaciones-tecnicas; CNIG download page https://pnoa.ign.es/pnoa-lidar/productos-a-descarga; accessed 2026-12-09 per ADR), with file-level evidence from docs/pnoa/research/sources/inspection.md (Vertical reference). |
| D-0040 | DTM real run (T-21): interpolation = linear (scipy.interpolate.LinearNDInterpolator), chosen on measured held-out comparison per SPEC 9.4: RMSE linear 0.5384 m vs IDW 0.6939 m; MAE 0.2497 m, bias 0.0012 m, max abs err 23.23 m; n=20,048 test points, 100,285 ground points, seed 0, holdout 0.2. Resolution = 1.0 m fallback per D-0034 density rule: class-2 density 3.29-4.69 pts/m2 over 9 tiles; only 2 of 9 tiles (323-4230: 4.14, 324-4230: 4.69) reach >=4.0 pts/m2 for 0.5 m, 7 below -> 1.0 m, no upsampling. Output processed/terrain/dtm.tif: linear, 1.0 m, 3000x3000, EPSG:25830, 9,000,000 cells, 0 NoData. Vertical reference verified (orthometric EGM2008-REDNAP, D-0032). Applies to T-21 and T-22 (manifest). | tests/pnoa/test_dtm.py::test_choose_resolution_mixed_tiles_use_conservative_fallback, tests/pnoa/test_dtm.py::test_compare_methods_measures_idw_and_linear_on_slope, tests/pnoa/test_dtm.py::test_run_writes_sidecar_with_decision_and_vertical_reference | active | T-21 real DTM run, data root /home/simulador/data/cordoba_pnoa (dtm.tif and sidecar not readable from repo); docs/pnoa/verify/verify-2026-12-12-T-21.md:33-36; SPEC 9.4 (SPEC.md:379-395), SPEC 11 (SPEC.md:549-554); D-0031, D-0032, D-0034; seed/holdout defaults tools/pnoa_preprocessor/src/pnoa_preprocessor/dtm.py:41-42. |
| D-0041 | DTM acceptance and Phase 2 gate (T-15): DTM (linear, 1.0 m, EPSG:25830, orthometric EGM2008-REDNAP, Z preserved, no transform; D-0040) ACCEPTED FOR PILOT with documented limitations, NOT for production. Acceptance thresholds (justified by PNOA 2nd/3rd coverage accuracy): |bias| <= 0.30 m, RMSE <= 0.40 m, p95 |diff| <= 0.60 m, max |diff| <= 1.20 m (or every exceedance traceable to a documented cause), seam mean jump <= 0.20 m and no single seam jump > 1.20 m unexplained; vertical reference must remain verified. Observed DTM vs MDT02: bias +0.306 m, RMSE 0.370 m, p95 0.609 m, max 7.87 m; the 10 worst points are construction/earthwork (one 357 px raised fill/platform cluster, x 323175-323197, y 4228886-4228911, class-6 building points present), not seams (none on a 512/tile boundary) or vegetation. Production stays blocked until the 10 worst points and the MDT02 header/realization are investigated. Phase 2 gate (proposal): DTM accepted for pilot, providers T-30/T-31 may proceed, production still blocked pending T-15 Z benchmark completion (vertex 88051 Pino is not usable as ground control: alt_orto 774.315 m is the base of the pillar on a base block, not terrain; MDT02 realization unconfirmed). T-15 remains in progress until geodesy-specialist confirms or refutes the +0.306 m bias. Vertex 88051 Pino supports the orthometric realization (alt_elip - alt_orto = 828.863 - 774.315 = 54.548 m ~ EGM2008-REDNAP). vertical_reference_status remains verified (D-0032). | pending | pending_check | docs/pnoa/research/geodesy/vertex-088051-pino.md (T-15 part 2: inputs §0 lines 7-12, vertex check lines 27-29, bias lines 33-39, acceptance decision/thresholds lines 41-71, vertical status lines 73-75); docs/pnoa/research/geodesy/t15-part4-worst-points.md (T-15 part 4: worst-points table lines 36-47, classification line 51, seam check lines 53-57); T-15b real run comparison_report_union.json (bias +0.306, RMSE 0.370, p95 0.609, max 7.87 m) as reported in the T-15b row of docs/pnoa/sprint-current.md; D-0032, D-0040. |

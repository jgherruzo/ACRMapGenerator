<!-- GENERATED from agents/policy/agent_policy.json by scripts/agents/gen_agents.py. Do not edit; change the policy and regenerate. -->
<!-- view-sources: {"docs/pnoa/SPEC.md": "1b9d92658085562d78da4a79e32a8e355985e318162efc896169786eebbbd463", "docs/pnoa/decisions-ledger.yaml": "97e7f317c962a68eec869662286cdc7c0eab381e54be2b0084c3ee308492d7a1"} -->
# Pack for `laz-specialist`

> Generated view, not normative. If it disagrees with its source, the source wins: say so in your report. If this view is missing or reported STALE, read sections 3.2, 4, 9.1, 9.2, 9.3, 9.7, 16, 17 of `docs/pnoa/SPEC.md` directly and say that you did.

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

### 9.7 `build_tile_index.py`

Build a spatial index of LAZ tiles.

Each record must include: - Stable tile ID. - Relative path. - Bounds in
target CRS. - Source CRS. - Point count. - Class histogram (if
available). - Acquisition/source metadata. - Checksum. - Vertical
reference status.

The index must support fast selection of all tiles intersecting a route
bounding box plus buffer. Use GeoJSON, GeoPackage, SQLite/RTree or the
repository's existing index format. Prefer existing project conventions.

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
| D-0028 | Reorder Phase 1/Phase 2 (human approval, 2026-12-08): /source-check inactive-path constraint — Phase 1 inspection (`bash scripts/agents/run_pnoa.sh inspect`) needs `tools/pnoa_preprocessor`, which does not exist yet (implementation-map.md Phase 2: package MISSING, recon-notes.md :329). Therefore the first rows of Phase 2 are pulled forward ahead of the Phase 1 inspection and the Phase 1 gate: (a) preprocess-lead creates the package skeleton (tools/pnoa_preprocessor/pyproject.toml, src/pnoa_preprocessor/{__init__,config,cli}.py, config.example.yaml, thin scripts/pnoa/*.py); (b) laz-specialist writes tools/pnoa_preprocessor/src/pnoa_preprocessor/inspect.py; (c) test-specialist writes tests/pnoa/**. Only after the human downloads the T-03 tiles into raw/laz/ and runs `setup_data_root.sh --freeze-raw` are these run: `run_pnoa.sh inspect` on the raw tiles -> T-08 summary -> T-09 definitive geodesy ADR -> Phase 1 gate. The full Phase 2 preprocessor (DTM/DSM/CHM/intensity/manifest) still follows the Phase 1 gate; this reordering only pulls skeleton + inspect + its tests forward. A PRELIMINARY geodesy ADR (official documentation only, non-binding, vertical remains UNCONFIRMED) is allowed before download. Context: route file is pilot/espiel_ss4.route.geojson (not the spec sample pilot/cordoba_stage.geojson); tile_buffer_m=100, corridor_buffer_m=60 (SPEC 11). Sprint order: T-05/T-06/T-07 before T-08; T-09 before the Phase 1 gate. | pending | pending_check | Human gate approval, 2026-12-08 (T-11 row in sprint-current.md, spec-keeper / pnoa-director); implementation-map.md Phase 2 (tools/pnoa_preprocessor package MISSING today, recon-notes.md :329); sprint-current.md rows T-05, T-06, T-07, T-08, T-09 (status todo); SPEC 11 (SPEC.md:562-565: corridor_buffer_m=60, tile_buffer_m=100, pilot route_file ./pilot/cordoba_stage.geojson — the human-approved file is pilot/espiel_ss4.route.geojson); scripts/agents/setup_data_root.sh:5,16 (--freeze-raw); .opencode/commands/source-check.md:8 (download tiles into raw/laz/, then freeze). |
| D-0033 | Route coverage: route geometry pilot/espiel_ss4.route.geojson is EPSG:4326 (lon/lat); reprojected with pyproj to the tile CRS EPSG:25830 (working CRS, SPEC 11/SPEC 19). tile_buffer_m = 100 m (config default, SPEC 11). Route bbox EPSG:25830: E 322664.413-324751.980, N 4228047.772-4229358.492 m. Buffered bbox (100 m): E 322564.413-324851.980, N 4227947.772-4229458.492 m. Tile union bounds EPSG:25830: E 322000.0-324999.999, N 4227000.0-4229999.999 m — the buffered route bbox lies inside the 9-tile union. Intersecting tiles: 9 — all downloaded LAZ (easting tiles 322/323/324 x northing tiles 4228/4229/4230). Verdict: covered = true, gaps_m {west: 0, south: 0, east: 0, north: 0}. Caveat: axis-aligned bbox containment over the 1 km tile grid; does not prove per-point coverage. | tests/pnoa/test_inspect.py::test_route_coverage_inside_tiles | active | docs/pnoa/research/sources/inspection.md (T-08b route coverage; `bash scripts/agents/run_pnoa.sh inspect --route pilot/espiel_ss4.route.geojson`, exit code 0; Route coverage section), plus the T-08b run log. |
| D-0037 | ACRMapGenerator v0.7.0 (merge 712fbcc) contract facts binding our providers: no GridProvider or PointCloudProvider signature change (registry.py:149-151 fetch_bbox; :160-165 tiles/read_near byte-identical pre/post merge; core/laz.read(path)->Points signature unchanged at :39). KINDS gains "landcover" (registry.py:26); SourceInfo gains optional classes: tuple[int, ...] = () (registry.py:94-97); SourceInfo.density optional, 0 = unknown (v0.7.0-impact.md §4). New scenery step (process/scenery.py, pipeline.py:439-458) reads provider.read_near and needs Points x,y,z,classification: classes 2/8 ground, 3 low vegetation, 4/5 trees, 6 buildings; 7/18 noise filtered; density >= 4.0 pts/m2 via SourceInfo.density (scenery.py:36, 72-74; data_support :70-78). Intensity step (process/pointcloud.py:109-115) needs classification==2, last_return, x,y,intensity. Full Points (x,y,z,intensity,classification,last_return) satisfies both steps (core/copc.py:50-57); laz.py adds parallel selective decompression for formats 6-10, near() (:113-144) and resumable download() (:147-172); fetch_pointcloud(stage)->Path unchanged (pointcloud.py:81). Therefore sources/pointcloud/cordoba_pnoa.py must return full Points and declare SourceInfo.classes and density; landcover provider optional (v0.7.0-impact.md §5). PNOA LiDAR actually carrying classes 3-6 remains UNCONFIRMED (v0.7.0-impact.md §6). | pending | active | docs/pnoa/recon/v0.7.0-impact.md (T-18 recon of merge 712fbcc); src/acr_map_generator/core/registry.py:26, 94-97, 149-151, 160-165; process/scenery.py:36-41, 70-78; pipeline.py:439-458; process/pointcloud.py:109-115; core/laz.py:39, 113-144, 147-172; core/copc.py:50-57. |

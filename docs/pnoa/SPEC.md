# SPEC.md --- PNOA LiDAR Preprocessing and Local Data Integration for ACRMapGenerator

**Project:** Córdoba, Andalusia, Spain --- PNOA LiDAR preprocessing for
ACRMapGenerator\
**Implementation strategy:** External preprocessing (Approach B),
followed by thin local-data providers/adapters in ACRMapGenerator\
**Primary outcome:** Build a rally stage using high-resolution Spanish
PNOA LiDAR-derived terrain and point-cloud data, without changing
ACRMapGenerator's Stage IR or downstream builder contract.

------------------------------------------------------------------------

## 1. Mission and scope

Implement a reproducible pipeline that prepares official Spanish PNOA
LiDAR data for use by ACRMapGenerator.

The pipeline must:

1.  Accept original PNOA LAZ tiles and optional PNOA
    elevation/orthophoto products.
2.  Inspect and validate source metadata, CRS, vertical reference,
    classification, density and coverage.
3.  Produce terrain rasters and retain classified point clouds suitable
    for ACRMapGenerator's existing terrain, canopy and point-cloud
    workflows.
4.  Expose the prepared data to ACRMapGenerator through local
    providers/adapters.
5.  Preserve existing ACRMapGenerator interfaces and outputs wherever
    possible.
6.  Be testable on a small 5--10 km pilot rally route in Córdoba
    province before scaling to a larger area.

This is an implementation specification, not a claim that the
repository's current APIs have already been verified. The agent MUST
inspect the checked-out repository and adapt names/signatures to the
actual code. Do not invent interfaces or overwrite existing provider
contracts.

## 2. Non-goals

The first implementation does not need to:

-   Download or preprocess all of Córdoba province.
-   Implement a nationwide PNOA downloader or automatic national
    provider.
-   Replace ACRMapGenerator's road reconstruction algorithms.
-   Modify Stage IR or the .NET/game builder.
-   Produce survey-grade pavement condition data.
-   Infer lane markings, road defects or detailed kerbs from airborne
    LiDAR where the source density/resolution cannot support them.
-   Replace the existing imagery provider if Spain's PNOA orthophoto
    source already works.

## 3. Source data and authoritative references

Use official sources and retain source attribution and licence
information in the dataset manifest.

-   PNOA LiDAR third coverage / CNIG download catalogue:\
    https://centrodedescargas.cnig.es/CentroDescargas/lidar-tercera-cobertura
-   CNIG digital elevation models catalogue:\
    https://centrodedescargas.cnig.es/CentroDescargas/modelos-digitales-elevaciones
-   PNOA programme:\
    https://pnoa.ign.es/
-   REDIAM territorial data portal:\
    https://www.juntadeandalucia.es/medioambiente/portal/acceso-rediam
-   ACRMapGenerator repository:\
    https://github.com/icq4ever/ACRMapGenerator
-   ACRMapGenerator data-source documentation (verify current path in
    checkout):\
    https://github.com/icq4ever/ACRMapGenerator/blob/main/docs/data-sources.md
-   ACRMapGenerator architecture documentation (verify current path in
    checkout):\
    https://github.com/icq4ever/ACRMapGenerator/blob/main/docs/architecture.md

### 3.1 Source selection policy

Prefer PNOA third-coverage LAZ tiles for the pilot only after confirming
that the exact tiles covering the selected route are available and their
classification is adequate. Do not assume every tile has the same
acquisition date, point density, classification completeness, spectral
attributes or vertical datum.

If third-coverage data are unavailable or unsuitable for a pilot tile,
allow a documented fallback to another official PNOA coverage or a
suitable CNIG/REDIAM elevation product. Record the fallback in metadata.

Do not silently substitute Copernicus DEM or a coarse raster for PNOA.
If a fallback is used, report it clearly in logs and the manifest.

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

## 6. Repository reconnaissance --- mandatory first task

Before coding, inspect the current repository and produce a short
implementation note for the user/maintainer.

Inspect:

-   Repository tree and Python package layout.
-   `pyproject.toml`, requirements and supported Python versions.
-   `docs/data-sources.md` and `docs/architecture.md` (or current
    equivalents).
-   Existing terrain provider interface/base class and provider
    registration.
-   Existing canopy provider interface.
-   Existing point-cloud provider interface.
-   Existing LAZ reader and point data structure.
-   Existing corridor/terrain tile generation.
-   Existing point-cloud sampling and intensity raster generation.
-   Existing imagery provider for Spain/PNOA.
-   Existing manifest/provenance and cache mechanisms.
-   Existing tests and fixtures.

Search the codebase rather than assuming paths or signatures from this
specification. In particular, verify whether the following paths/classes
exist before modifying them:

-   `src/acr_map_generator/sources/terrain/`
-   `src/acr_map_generator/sources/canopy/`
-   `src/acr_map_generator/sources/pointcloud/`
-   `src/acr_map_generator/core/registry.py`
-   `src/acr_map_generator/core/laz.py`
-   `src/acr_map_generator/process/corridor.py`
-   `src/acr_map_generator/process/pointcloud.py`
-   `src/acr_map_generator/process/canopy.py`

Adapt to actual repository conventions. Do not create parallel
abstractions if existing ones can be extended.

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

## 10. ACRMapGenerator integration

Implement thin local providers that adapt prepared data to the existing
provider interfaces.

Potential files (only if consistent with actual package layout):

-   `sources/terrain/cordoba_pnoa.py`
-   `sources/canopy/cordoba_pnoa.py`
-   `sources/pointcloud/cordoba_pnoa.py`

### 10.1 Local terrain provider

Responsibilities: - Read the prepared DTM using raster windows. - Answer
the existing provider's coverage query. - Clip/resample to requested
bbox and resolution. - Preserve CRS, transform, NoData and vertical
metadata. - Avoid loading a province-scale raster fully into memory. -
Return exactly the file/object type expected by the existing terrain
interface.

### 10.2 Local canopy provider

Responsibilities: - Read prepared CHM/vegetation raster. - Return
requested windows in the exact existing grid-provider format. -
Correctly handle NoData and alignment. - If no valid canopy product
exists, report provider unavailable rather than returning an empty or
misleading raster.

### 10.3 Local point-cloud provider

Responsibilities: - Query the tile index for LAZ tiles intersecting
requested route/corridor bounds. - Reuse ACR's existing LAZ reader if it
supports the source LAS point format and required fields. - Return the
point data structure expected by existing point-cloud algorithms. -
Apply spatial filtering using existing ACR behaviour/configuration. -
Preserve classification, intensity and return-number semantics. - Cache
reads and avoid repeatedly decompressing entire tiles. - Support
overlapping tile edges without duplicating points in a way that biases
intensity/point counts. - Never return ground-only data when downstream
processing needs vegetation/buildings or all classified points.

### 10.4 Provider registration and selection

-   Register providers using the repository's existing registration
    mechanism.
-   Ensure provider selection is deterministic.
-   Allow explicit provider pinning in a stage configuration if the
    project supports it.
-   Local Córdoba provider must report coverage only where prepared data
    actually exist.
-   Existing provider selection and all non-Spanish workflows must
    remain unchanged.
-   Provider errors should explain missing data, CRS mismatch or
    unsupported point format.

### 10.5 Existing processing pipeline reuse

Reuse existing components for: - Corridor generation. - Terrain tile
creation. - Canopy analysis. - Point-cloud sampling/intensity
processing. - Road surface extraction. - Centreline refinement. -
Terrain mesh and Stage IR generation.

Do not duplicate these algorithms in the preprocessing package. The
preprocessing package prepares inputs; ACRMapGenerator remains
responsible for stage construction.

### 10.6 Imagery

First verify the existing PNOA-MA imagery provider and its
licence/attribution. If it already covers Córdoba and meets the
project's needs, reuse it unchanged. Only add an imagery adapter if the
existing implementation demonstrably cannot supply the required imagery.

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

## 13. Testing requirements

Use the repository's existing test framework (expected to be pytest if
already configured; verify).

### 13.1 Unit tests

-   LAZ metadata inspection.
-   Classification histogram and class filtering.
-   CRS parsing and reprojection metadata.
-   Vertical-reference handling and failure states.
-   Raster transform, bounds, resolution and NoData.
-   DTM generation on a synthetic known surface.
-   DSM/DTM alignment and CHM calculation.
-   Intensity mean and count raster calculations.
-   Tile index intersection queries.
-   Provider coverage and bbox/window extraction.
-   Duplicate points at tile boundaries.

### 13.2 Synthetic fixtures

Create small synthetic LAS/LAZ and GeoTIFF fixtures with: - Known
EPSG:25830 coordinates. - Known elevations (e.g. a plane and a small
slope). - Known classes (ground, vegetation, building). - Known
intensity values. - Known return numbers. - A deliberately missing
region/NoData area.

Tests must not require network access or real PNOA downloads.

### 13.3 Integration tests

Use a small local fixture dataset to: 1. Run preprocessing. 2. Build the
tile index. 3. Instantiate all available local providers. 4. Request
terrain and point data for a test bbox. 5. Feed provider outputs into
the existing ACR processing path. 6. Verify that a Stage IR/build
artefact is produced, if the project test environment supports it.

### 13.4 Regression tests

Run the existing test suite and at least one existing non-Spanish sample
workflow. Ensure: - Existing provider priority/selection is unchanged. -
Existing French/Catalan/other supported routes still work. - Stage IR
schema is unchanged. - No unrelated provider behaviour changes.

## 14. Pilot acceptance criteria

The pilot is complete only when all of the following are true:

1.  One 5--10 km Córdoba rally route is represented by a route geometry
    file (GeoJSON or the format ACR already accepts).
2.  Every required PNOA tile intersecting the route plus buffer is
    identified and downloaded or explicitly reported unavailable.
3.  Original LAZ inputs are preserved and checksummed.
4.  CRS and vertical reference are verified or the dataset is explicitly
    blocked from production use.
5.  A defensible DTM is generated at the best supported resolution
    (target 0.5 m; fallback documented).
6.  Classified point-cloud data are accessible through the local
    provider.
7.  ACR's existing point-cloud/intensity and road extraction path
    consumes the local data.
8.  ACR's existing terrain workflow consumes the local DTM.
9.  A stage build completes without modifying Stage IR or the builder
    contract.
10. A visual and numeric comparison is produced against the existing
    terrain source (e.g. Copernicus fallback).
11. Tests pass and the validation report has no unresolved hard
    failures.
12. Source attribution and licence information are retained.

Do not claim success merely because the rasters open in QGIS. The actual
ACR stage pipeline must consume them.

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

## 18. Documentation deliverables

Add: - `scripts/pnoa/README.md` (or equivalent): installation, data
acquisition and command examples. - A sample config file. - A
description of the output directory and manifest. - A source
attribution/licence note. - A troubleshooting section. - A short ACR
integration note explaining how to configure the local data root and
select providers. - A pilot validation report with known limitations.

Do not commit large LAZ, GeoTIFF or orthophoto data to Git. Add suitable
data/cache paths to `.gitignore`.

## 19. Suggested implementation sequence

### Phase 0 --- Repository reconnaissance

-   Inspect actual APIs, paths, tests and provider contracts.
-   Write a short mapping from this specification to real repository
    files.
-   Identify any mismatch with assumptions in this document.

### Phase 1 --- Small data sample

-   Select a 5--10 km pilot route in Córdoba province.
-   Download only intersecting PNOA tiles plus buffer.
-   Inspect source metadata and classification.
-   Verify CRS, vertical datum, point density and product availability.

### Phase 2 --- Preprocessor

-   Implement inspection and validation.
-   Implement ground/classified LAZ preparation.
-   Generate DTM and optional DSM/CHM.
-   Generate intensity and point-count rasters.
-   Build tile index and manifest.

### Phase 3 --- Local ACR adapters

-   Implement terrain provider.
-   Implement point-cloud provider.
-   Implement canopy provider only if required by the existing ACR
    workflow.
-   Register providers using existing architecture.
-   Reuse existing LAZ reader and processing algorithms.

### Phase 4 --- End-to-end pilot

-   Run a real route through ACR.
-   Compare against current terrain source.
-   Validate road geometry, terrain mesh and Stage IR.
-   Test in game if the build environment is available.

### Phase 5 --- Hardening and scale-up

-   Add robust caching/idempotency.
-   Improve seam and vertical QA.
-   Document data acquisition.
-   Expand to additional routes/tiles.
-   Only consider province-wide processing after the pilot is accepted.

## 20. Agent execution rules

The coding agent executing this specification MUST:

1.  Start with repository reconnaissance; do not immediately write code.
2.  Inspect actual source files and tests before assuming class names or
    signatures.
3.  Produce a concise implementation map listing the exact files to
    add/change and the existing interfaces they satisfy.
4.  Implement incrementally, with tests for each module.
5.  Keep preprocessing dependencies separate from the core runtime where
    possible.
6.  Preserve existing provider behaviour and Stage IR compatibility.
7.  Never invent source metadata, CRS, vertical datum, acquisition date,
    licence or download availability.
8.  Never silently substitute a lower-resolution dataset.
9.  Preserve original LAZ inputs and provenance.
10. Run tests and report exact commands/results.
11. Report any work not completed and any assumptions requiring human
    confirmation.
12. Do not claim a playable stage unless the actual stage build
    succeeds; do not claim in-game validation unless it has been
    performed.

### Required final report from the agent

At completion, provide:

-   Repository reconnaissance summary.
-   Exact files added/modified.
-   Dependency changes.
-   Commands to download/process/validate a pilot dataset.
-   Dataset source, tile IDs, CRS and vertical reference status.
-   Processing outputs and resolutions.
-   Test commands and results.
-   End-to-end ACR build result.
-   Known limitations and remaining work.

------------------------------------------------------------------------

## 21. Definition of done

The project is done when a maintainer can provide a small set of
official PNOA source tiles and a route geometry, run the documented
preprocessing commands, configure ACRMapGenerator to use the generated
local products, and successfully build a rally stage through the
existing pipeline---with traceable provenance, validated
coordinate/elevation handling, automated tests and no regressions to
existing data providers.

**Priority:** correctness of CRS/vertical reference and successful
end-to-end ACR integration take precedence over processing the entire
province or producing every optional raster.

<!-- GENERATED from agents/policy/agent_policy.json by scripts/agents/gen_agents.py. Do not edit; change the policy and regenerate. -->
<!-- view-sources: {"docs/pnoa/SPEC.md": "1b9d92658085562d78da4a79e32a8e355985e318162efc896169786eebbbd463", "docs/pnoa/decisions-ledger.yaml": "3cb5b33e3944b81da7fc7562cec6eb1cf95c83216cc05301706b9688d41632c0"} -->
# Pack for `repo-scout`

> Generated view, not normative. If it disagrees with its source, the source wins: say so in your report. If this view is missing or reported STALE, read sections 6, 7, 8, 10, 13.4, 18 of `docs/pnoa/SPEC.md` directly and say that you did.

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

### 13.4 Regression tests

Run the existing test suite and at least one existing non-Spanish sample
workflow. Ensure: - Existing provider priority/selection is unchanged. -
Existing French/Catalan/other supported routes still work. - Stage IR
schema is unchanged. - No unrelated provider behaviour changes.

## 18. Documentation deliverables

Add: - `scripts/pnoa/README.md` (or equivalent): installation, data
acquisition and command examples. - A sample config file. - A
description of the output directory and manifest. - A source
attribution/licence note. - A troubleshooting section. - A short ACR
integration note explaining how to configure the local data root and
select providers. - A pilot validation report with known limitations.

Do not commit large LAZ, GeoTIFF or orthophoto data to Git. Add suitable
data/cache paths to `.gitignore`.


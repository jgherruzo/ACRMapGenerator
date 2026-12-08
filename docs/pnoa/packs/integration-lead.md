<!-- GENERATED from agents/policy/agent_policy.json by scripts/agents/gen_agents.py. Do not edit; change the policy and regenerate. -->
<!-- view-sources: {"docs/pnoa/SPEC.md": "1b9d92658085562d78da4a79e32a8e355985e318162efc896169786eebbbd463", "docs/pnoa/decisions-ledger.yaml": "ecfce54c86b57bf500be8a74d59ae5b7cd2ec2e0013fb6862724aeacc0f7d53c"} -->
# Pack for `integration-lead`

> Generated view, not normative. If it disagrees with its source, the source wins: say so in your report. If this view is missing or reported STALE, read sections 10, 13.3, 13.4, 14, 18 of `docs/pnoa/SPEC.md` directly and say that you did.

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

## 18. Documentation deliverables

Add: - `scripts/pnoa/README.md` (or equivalent): installation, data
acquisition and command examples. - A sample config file. - A
description of the output directory and manifest. - A source
attribution/licence note. - A troubleshooting section. - A short ACR
integration note explaining how to configure the local data root and
select providers. - A pilot validation report with known limitations.

Do not commit large LAZ, GeoTIFF or orthophoto data to Git. Add suitable
data/cache paths to `.gitignore`.


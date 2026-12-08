<!-- GENERATED from agents/policy/agent_policy.json by scripts/agents/gen_agents.py. Do not edit; change the policy and regenerate. -->
<!-- view-sources: {"docs/pnoa/SPEC.md": "1b9d92658085562d78da4a79e32a8e355985e318162efc896169786eebbbd463", "docs/pnoa/decisions-ledger.yaml": "7b9d72f5fdf00e4e58eb81a7dc840498466b84fd3a3f03b6c4d360e6f613cf14"} -->
# Pack for `provider-specialist`

> Generated view, not normative. If it disagrees with its source, the source wins: say so in your report. If this view is missing or reported STALE, read sections 10, 13.1, 13.4 of `docs/pnoa/SPEC.md` directly and say that you did.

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

### 13.4 Regression tests

Run the existing test suite and at least one existing non-Spanish sample
workflow. Ensure: - Existing provider priority/selection is unchanged. -
Existing French/Catalan/other supported routes still work. - Stage IR
schema is unchanged. - No unrelated provider behaviour changes.


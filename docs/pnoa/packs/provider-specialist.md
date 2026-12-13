<!-- GENERATED from agents/policy/agent_policy.json by scripts/agents/gen_agents.py. Do not edit; change the policy and regenerate. -->
<!-- view-sources: {"docs/pnoa/SPEC.md": "1b9d92658085562d78da4a79e32a8e355985e318162efc896169786eebbbd463", "docs/pnoa/decisions-ledger.yaml": "3dfc98317f180bdd3553c5e50180aa5a83e858f031141d117684f4ea6a89135e"} -->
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

## Binding decisions for your role

| Id | Decision | Check | Status | Source |
| --- | --- | --- | --- | --- |
| D-0041 | DTM acceptance and Phase 2 gate (T-15): DTM (linear, 1.0 m, EPSG:25830, orthometric EGM2008-REDNAP, Z preserved, no transform; D-0040) ACCEPTED FOR PILOT with documented limitations, NOT for production. Acceptance thresholds (justified by PNOA 2nd/3rd coverage accuracy): |bias| <= 0.30 m, RMSE <= 0.40 m, p95 |diff| <= 0.60 m, max |diff| <= 1.20 m (or every exceedance traceable to a documented cause), seam mean jump <= 0.20 m and no single seam jump > 1.20 m unexplained; vertical reference must remain verified. Observed DTM vs MDT02: bias +0.306 m, RMSE 0.370 m, p95 0.609 m, max 7.87 m; the 10 worst points are construction/earthwork (one 357 px raised fill/platform cluster, x 323175-323197, y 4228886-4228911, class-6 building points present), not seams (none on a 512/tile boundary) or vegetation. Production stays blocked until the 10 worst points and the MDT02 header/realization are investigated. Phase 2 gate (proposal): DTM accepted for pilot, providers T-30/T-31 may proceed, production still blocked pending T-15 Z benchmark completion (vertex 88051 Pino is not usable as ground control: alt_orto 774.315 m is the base of the pillar on a base block, not terrain; MDT02 realization unconfirmed). T-15 remains in progress until geodesy-specialist confirms or refutes the +0.306 m bias. Vertex 88051 Pino supports the orthometric realization (alt_elip - alt_orto = 828.863 - 774.315 = 54.548 m ~ EGM2008-REDNAP). vertical_reference_status remains verified (D-0032). | pending | pending_check | docs/pnoa/research/geodesy/vertex-088051-pino.md (T-15 part 2: inputs §0 lines 7-12, vertex check lines 27-29, bias lines 33-39, acceptance decision/thresholds lines 41-71, vertical status lines 73-75); docs/pnoa/research/geodesy/t15-part4-worst-points.md (T-15 part 4: worst-points table lines 36-47, classification line 51, seam check lines 53-57); T-15b real run comparison_report_union.json (bias +0.306, RMSE 0.370, p95 0.609, max 7.87 m) as reported in the T-15b row of docs/pnoa/sprint-current.md; D-0032, D-0040. |

<!-- GENERATED from agents/policy/agent_policy.json by scripts/agents/gen_agents.py. Do not edit; change the policy and regenerate. -->
# Pack for `test-specialist`

Extracts of docs/pnoa/SPEC.md relevant to your role. Read this instead of the whole spec.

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


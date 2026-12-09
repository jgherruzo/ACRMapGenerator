<!-- GENERATED from agents/policy/agent_policy.json by scripts/agents/gen_agents.py. Do not edit; change the policy and regenerate. -->
<!-- view-sources: {"docs/pnoa/SPEC.md": "1b9d92658085562d78da4a79e32a8e355985e318162efc896169786eebbbd463", "docs/pnoa/decisions-ledger.yaml": "d3f244c97a80821a1e3ff62cbff4ecfabf90069c82237210e34bc83e18922cfd"} -->
# Pack for `qa-lead`

> Generated view, not normative. If it disagrees with its source, the source wins: say so in your report. If this view is missing or reported STALE, read sections 9.8, 13, 14, 15 of `docs/pnoa/SPEC.md` directly and say that you did.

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


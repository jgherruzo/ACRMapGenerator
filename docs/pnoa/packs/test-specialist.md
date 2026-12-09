<!-- GENERATED from agents/policy/agent_policy.json by scripts/agents/gen_agents.py. Do not edit; change the policy and regenerate. -->
<!-- view-sources: {"docs/pnoa/SPEC.md": "1b9d92658085562d78da4a79e32a8e355985e318162efc896169786eebbbd463", "docs/pnoa/decisions-ledger.yaml": "d3f244c97a80821a1e3ff62cbff4ecfabf90069c82237210e34bc83e18922cfd"} -->
# Pack for `test-specialist`

> Generated view, not normative. If it disagrees with its source, the source wins: say so in your report. If this view is missing or reported STALE, read sections 13 of `docs/pnoa/SPEC.md` directly and say that you did.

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

## Binding decisions for your role

| Id | Decision | Check | Status | Source |
| --- | --- | --- | --- | --- |
| D-0028 | Reorder Phase 1/Phase 2 (human approval, 2026-12-08): /source-check inactive-path constraint — Phase 1 inspection (`bash scripts/agents/run_pnoa.sh inspect`) needs `tools/pnoa_preprocessor`, which does not exist yet (implementation-map.md Phase 2: package MISSING, recon-notes.md :329). Therefore the first rows of Phase 2 are pulled forward ahead of the Phase 1 inspection and the Phase 1 gate: (a) preprocess-lead creates the package skeleton (tools/pnoa_preprocessor/pyproject.toml, src/pnoa_preprocessor/{__init__,config,cli}.py, config.example.yaml, thin scripts/pnoa/*.py); (b) laz-specialist writes tools/pnoa_preprocessor/src/pnoa_preprocessor/inspect.py; (c) test-specialist writes tests/pnoa/**. Only after the human downloads the T-03 tiles into raw/laz/ and runs `setup_data_root.sh --freeze-raw` are these run: `run_pnoa.sh inspect` on the raw tiles -> T-08 summary -> T-09 definitive geodesy ADR -> Phase 1 gate. The full Phase 2 preprocessor (DTM/DSM/CHM/intensity/manifest) still follows the Phase 1 gate; this reordering only pulls skeleton + inspect + its tests forward. A PRELIMINARY geodesy ADR (official documentation only, non-binding, vertical remains UNCONFIRMED) is allowed before download. Context: route file is pilot/espiel_ss4.route.geojson (not the spec sample pilot/cordoba_stage.geojson); tile_buffer_m=100, corridor_buffer_m=60 (SPEC 11). Sprint order: T-05/T-06/T-07 before T-08; T-09 before the Phase 1 gate. | pending | pending_check | Human gate approval, 2026-12-08 (T-11 row in sprint-current.md, spec-keeper / pnoa-director); implementation-map.md Phase 2 (tools/pnoa_preprocessor package MISSING today, recon-notes.md :329); sprint-current.md rows T-05, T-06, T-07, T-08, T-09 (status todo); SPEC 11 (SPEC.md:562-565: corridor_buffer_m=60, tile_buffer_m=100, pilot route_file ./pilot/cordoba_stage.geojson — the human-approved file is pilot/espiel_ss4.route.geojson); scripts/agents/setup_data_root.sh:5,16 (--freeze-raw); .opencode/commands/source-check.md:8 (download tiles into raw/laz/, then freeze). |

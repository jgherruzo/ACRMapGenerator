<!-- GENERATED from agents/policy/agent_policy.json by scripts/agents/gen_agents.py. Do not edit; change the policy and regenerate. -->
<!-- view-sources: {"docs/pnoa/SPEC.md": "1b9d92658085562d78da4a79e32a8e355985e318162efc896169786eebbbd463", "docs/pnoa/decisions-ledger.yaml": "97e7f317c962a68eec869662286cdc7c0eab381e54be2b0084c3ee308492d7a1"} -->
# Pack for `lidar-data-specialist`

> Generated view, not normative. If it disagrees with its source, the source wins: say so in your report. If this view is missing or reported STALE, read sections 3, 4.1, 4.2, 9.1, 9.2, 12 of `docs/pnoa/SPEC.md` directly and say that you did.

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

## Binding decisions for your role

| Id | Decision | Check | Status | Source |
| --- | --- | --- | --- | --- |
| D-0028 | Reorder Phase 1/Phase 2 (human approval, 2026-12-08): /source-check inactive-path constraint — Phase 1 inspection (`bash scripts/agents/run_pnoa.sh inspect`) needs `tools/pnoa_preprocessor`, which does not exist yet (implementation-map.md Phase 2: package MISSING, recon-notes.md :329). Therefore the first rows of Phase 2 are pulled forward ahead of the Phase 1 inspection and the Phase 1 gate: (a) preprocess-lead creates the package skeleton (tools/pnoa_preprocessor/pyproject.toml, src/pnoa_preprocessor/{__init__,config,cli}.py, config.example.yaml, thin scripts/pnoa/*.py); (b) laz-specialist writes tools/pnoa_preprocessor/src/pnoa_preprocessor/inspect.py; (c) test-specialist writes tests/pnoa/**. Only after the human downloads the T-03 tiles into raw/laz/ and runs `setup_data_root.sh --freeze-raw` are these run: `run_pnoa.sh inspect` on the raw tiles -> T-08 summary -> T-09 definitive geodesy ADR -> Phase 1 gate. The full Phase 2 preprocessor (DTM/DSM/CHM/intensity/manifest) still follows the Phase 1 gate; this reordering only pulls skeleton + inspect + its tests forward. A PRELIMINARY geodesy ADR (official documentation only, non-binding, vertical remains UNCONFIRMED) is allowed before download. Context: route file is pilot/espiel_ss4.route.geojson (not the spec sample pilot/cordoba_stage.geojson); tile_buffer_m=100, corridor_buffer_m=60 (SPEC 11). Sprint order: T-05/T-06/T-07 before T-08; T-09 before the Phase 1 gate. | pending | pending_check | Human gate approval, 2026-12-08 (T-11 row in sprint-current.md, spec-keeper / pnoa-director); implementation-map.md Phase 2 (tools/pnoa_preprocessor package MISSING today, recon-notes.md :329); sprint-current.md rows T-05, T-06, T-07, T-08, T-09 (status todo); SPEC 11 (SPEC.md:562-565: corridor_buffer_m=60, tile_buffer_m=100, pilot route_file ./pilot/cordoba_stage.geojson — the human-approved file is pilot/espiel_ss4.route.geojson); scripts/agents/setup_data_root.sh:5,16 (--freeze-raw); .opencode/commands/source-check.md:8 (download tiles into raw/laz/, then freeze). |
| D-0031 | Pilot source product: PNOA LiDAR 3rd coverage, Andalucia 2024, NPC02 classified point cloud, huso 30, 1x1 km tiles, LAZ 1.4 PDRF8. Nine tiles covering the route plus 100 m buffer: PNOA_2024_AND_322-4228_H30_NPC02.LAZ, 322-4229, 322-4230, 323-4228, 323-4229, 323-4230, 324-4228, 324-4229, 324-4230. Total 79,643,751 points (per tile 8,843,800 / 8,947,464 / 9,575,536 / 7,536,317 / 8,576,347 / 9,616,005 / 6,807,011 / 10,131,735 / 9,609,536 in table order). Class 2 (ground) present in all 9 tiles. Density 6.807025-10.131755 pts/m2, all tiles >= 5 pts/m2. Intensity, RGB, NIR and GPS time present on every tile. Union bounds EPSG:25830: E 322000.0-324999.999, N 4227000.0-4229999.999, Z 466.567-778.704. Original LAZ immutable; derived data goes to processed/ under the data root with checksums and provenance (SPEC 3.2, 9.3, 16; D-0012). | tests/pnoa/test_inspect.py::test_single_tile_report, tests/pnoa/test_inspect.py::test_multiple_tiles_union_bounds | active | docs/pnoa/research/sources/inspection.md (T-08; `bash scripts/agents/run_pnoa.sh inspect`, exit code 0; per-tile table and Aggregate), consistent with docs/pnoa/research/geodesy/adr.md scope (T-09) and the sprint-current.md Phase 1 human-download record (9 raw tiles frozen with SHA256SUMS). |

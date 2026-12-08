<!-- GENERATED from agents/policy/agent_policy.json by scripts/agents/gen_agents.py. Do not edit; change the policy and regenerate. -->
<!-- view-sources: {"docs/pnoa/SPEC.md": "1b9d92658085562d78da4a79e32a8e355985e318162efc896169786eebbbd463", "docs/pnoa/decisions-ledger.yaml": "7b9d72f5fdf00e4e58eb81a7dc840498466b84fd3a3f03b6c4d360e6f613cf14"} -->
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


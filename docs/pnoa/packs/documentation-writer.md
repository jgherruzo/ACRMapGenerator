<!-- GENERATED from agents/policy/agent_policy.json by scripts/agents/gen_agents.py. Do not edit; change the policy and regenerate. -->
<!-- view-sources: {"docs/pnoa/SPEC.md": "1b9d92658085562d78da4a79e32a8e355985e318162efc896169786eebbbd463", "docs/pnoa/decisions-ledger.yaml": "7b9d72f5fdf00e4e58eb81a7dc840498466b84fd3a3f03b6c4d360e6f613cf14"} -->
# Pack for `documentation-writer`

> Generated view, not normative. If it disagrees with its source, the source wins: say so in your report. If this view is missing or reported STALE, read sections 3, 11, 12, 18 of `docs/pnoa/SPEC.md` directly and say that you did.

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

## 18. Documentation deliverables

Add: - `scripts/pnoa/README.md` (or equivalent): installation, data
acquisition and command examples. - A sample config file. - A
description of the output directory and manifest. - A source
attribution/licence note. - A troubleshooting section. - A short ACR
integration note explaining how to configure the local data root and
select providers. - A pilot validation report with known limitations.

Do not commit large LAZ, GeoTIFF or orthophoto data to Git. Add suitable
data/cache paths to `.gitignore`.


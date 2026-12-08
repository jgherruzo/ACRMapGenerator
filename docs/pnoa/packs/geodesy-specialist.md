<!-- GENERATED from agents/policy/agent_policy.json by scripts/agents/gen_agents.py. Do not edit; change the policy and regenerate. -->
<!-- view-sources: {"docs/pnoa/SPEC.md": "1b9d92658085562d78da4a79e32a8e355985e318162efc896169786eebbbd463", "docs/pnoa/decisions-ledger.yaml": "ecfce54c86b57bf500be8a74d59ae5b7cd2ec2e0013fb6862724aeacc0f7d53c"} -->
# Pack for `geodesy-specialist`

> Generated view, not normative. If it disagrees with its source, the source wins: say so in your report. If this view is missing or reported STALE, read sections 3.2, 4, 5.2, 12, 15 of `docs/pnoa/SPEC.md` directly and say that you did.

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

## 4. Coordinate reference systems and units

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

### 4.3 Units

-   Horizontal coordinates: metres.
-   Elevation: metres.
-   Raster pixel size: metres.
-   Intensity: preserve native numeric values; do not assume calibrated
    reflectance.

### 5.2 Raster requirements

For each raster, record and validate:

-   CRS.
-   Transform/georeferencing.
-   Pixel size.
-   Width and height.
-   Bounds.
-   Data type.
-   NoData value.
-   Compression and tiling.
-   Vertical reference.
-   Source tiles and processing parameters.

Recommended: - DTM/DSM/CHM: Float32 GeoTIFF, tiled and compressed;
create COG if the installed GDAL tooling supports it. - Intensity:
Float32 or an appropriate native-preserving type, with documented
scaling. - Ground count: UInt16/UInt32 as appropriate. - NoData: use a
consistent explicit value (e.g. -9999 for float rasters), never conflate
zero elevation/intensity with NoData.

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


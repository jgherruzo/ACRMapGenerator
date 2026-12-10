<!-- GENERATED from agents/policy/agent_policy.json by scripts/agents/gen_agents.py. Do not edit; change the policy and regenerate. -->
<!-- view-sources: {"docs/pnoa/SPEC.md": "1b9d92658085562d78da4a79e32a8e355985e318162efc896169786eebbbd463", "docs/pnoa/decisions-ledger.yaml": "3cb5b33e3944b81da7fc7562cec6eb1cf95c83216cc05301706b9688d41632c0"} -->
# Pack for `spec-keeper`

> Generated view, not normative. If it disagrees with its source, the source wins: say so in your report. If this view is missing or reported STALE, read sections 1, 2, 12, 14, 20, 21 of `docs/pnoa/SPEC.md` directly and say that you did.

## 1. Mission and scope

Implement a reproducible pipeline that prepares official Spanish PNOA
LiDAR data for use by ACRMapGenerator.

The pipeline must:

1.  Accept original PNOA LAZ tiles and optional PNOA
    elevation/orthophoto products.
2.  Inspect and validate source metadata, CRS, vertical reference,
    classification, density and coverage.
3.  Produce terrain rasters and retain classified point clouds suitable
    for ACRMapGenerator's existing terrain, canopy and point-cloud
    workflows.
4.  Expose the prepared data to ACRMapGenerator through local
    providers/adapters.
5.  Preserve existing ACRMapGenerator interfaces and outputs wherever
    possible.
6.  Be testable on a small 5--10 km pilot rally route in Córdoba
    province before scaling to a larger area.

This is an implementation specification, not a claim that the
repository's current APIs have already been verified. The agent MUST
inspect the checked-out repository and adapt names/signatures to the
actual code. Do not invent interfaces or overwrite existing provider
contracts.

## 2. Non-goals

The first implementation does not need to:

-   Download or preprocess all of Córdoba province.
-   Implement a nationwide PNOA downloader or automatic national
    provider.
-   Replace ACRMapGenerator's road reconstruction algorithms.
-   Modify Stage IR or the .NET/game builder.
-   Produce survey-grade pavement condition data.
-   Infer lane markings, road defects or detailed kerbs from airborne
    LiDAR where the source density/resolution cannot support them.
-   Replace the existing imagery provider if Spain's PNOA orthophoto
    source already works.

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

## 20. Agent execution rules

The coding agent executing this specification MUST:

1.  Start with repository reconnaissance; do not immediately write code.
2.  Inspect actual source files and tests before assuming class names or
    signatures.
3.  Produce a concise implementation map listing the exact files to
    add/change and the existing interfaces they satisfy.
4.  Implement incrementally, with tests for each module.
5.  Keep preprocessing dependencies separate from the core runtime where
    possible.
6.  Preserve existing provider behaviour and Stage IR compatibility.
7.  Never invent source metadata, CRS, vertical datum, acquisition date,
    licence or download availability.
8.  Never silently substitute a lower-resolution dataset.
9.  Preserve original LAZ inputs and provenance.
10. Run tests and report exact commands/results.
11. Report any work not completed and any assumptions requiring human
    confirmation.
12. Do not claim a playable stage unless the actual stage build
    succeeds; do not claim in-game validation unless it has been
    performed.

### Required final report from the agent

At completion, provide:

-   Repository reconnaissance summary.
-   Exact files added/modified.
-   Dependency changes.
-   Commands to download/process/validate a pilot dataset.
-   Dataset source, tile IDs, CRS and vertical reference status.
-   Processing outputs and resolutions.
-   Test commands and results.
-   End-to-end ACR build result.
-   Known limitations and remaining work.

------------------------------------------------------------------------

## 21. Definition of done

The project is done when a maintainer can provide a small set of
official PNOA source tiles and a route geometry, run the documented
preprocessing commands, configure ACRMapGenerator to use the generated
local products, and successfully build a rally stage through the
existing pipeline---with traceable provenance, validated
coordinate/elevation handling, automated tests and no regressions to
existing data providers.

**Priority:** correctness of CRS/vertical reference and successful
end-to-end ACR integration take precedence over processing the entire
province or producing every optional raster.


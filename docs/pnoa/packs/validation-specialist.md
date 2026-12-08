<!-- GENERATED from agents/policy/agent_policy.json by scripts/agents/gen_agents.py. Do not edit; change the policy and regenerate. -->
<!-- view-sources: {"docs/pnoa/SPEC.md": "1b9d92658085562d78da4a79e32a8e355985e318162efc896169786eebbbd463", "docs/pnoa/decisions-ledger.yaml": "e153b59c82d804a7bab20f578c21711638e56ddcd73cced6cc32653e4b0f91a0"} -->
# Pack for `validation-specialist`

> Generated view, not normative. If it disagrees with its source, the source wins: say so in your report. If this view is missing or reported STALE, read sections 5.2, 9.8, 14, 15 of `docs/pnoa/SPEC.md` directly and say that you did.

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


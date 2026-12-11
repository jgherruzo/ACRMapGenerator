<!-- GENERATED from agents/policy/agent_policy.json by scripts/agents/gen_agents.py. Do not edit; change the policy and regenerate. -->
<!-- view-sources: {"docs/pnoa/SPEC.md": "1b9d92658085562d78da4a79e32a8e355985e318162efc896169786eebbbd463", "docs/pnoa/decisions-ledger.yaml": "97e7f317c962a68eec869662286cdc7c0eab381e54be2b0084c3ee308492d7a1"} -->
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

## Binding decisions for your role

| Id | Decision | Check | Status | Source |
| --- | --- | --- | --- | --- |
| D-0032 | Horizontal reference: EPSG:25830 (ETRS89 / UTM 30N), verified header-confirmed on all 9 tiles (`crs: EPSG:25830`, `crs_source: header`; distinct [EPSG:25830], agree: true, missing_or_unknown none). No reprojection required. Vertical reference: not encoded in-file — T-08 reports no vertical CRS, no compound CRS and no header WKT vertical component on any tile; EPSG:25830 is horizontal-only and is not used to infer the vertical datum (SPEC 4.2). Vertical datum established by the governing product specification, not inferred: orthometric heights (cotas ortometricas), geoid EGM2008-REDNAP (Adaptacion del geoide mundial EGM08 a Espana) per IGN/CNIG Especificaciones Tecnicas de la clasificacion datos LiDAR 3a cobertura v260320 (20/03/2026) sections 1.c-1.d, corroborated by the PNOA-LiDAR specs table (orthometric heights, geoide de referencia EGM08), the CNIG 3rd-coverage download page (alturas ortometricas) and REDIAM Andalucia (altitudes ortometricas). Vertical reference status: verified (spec-established for this NPC02 product); the dataset is NOT production-blocked by vertical-reference unknown. Caveats explicit: no vertical CRS VLR/WKT in the LAZ headers, no per-tile geoid grid artifact bundled in the download, no independent Z-vs-benchmark measurement yet — benchmark consistency check against a trusted benchmark remains pending per SPEC 4.2/15 (SPEC 15); PNOA Z values are preserved as orthometric metres and no geoid/ellipsoid transform is applied. | tests/pnoa/test_inspect.py::test_single_tile_report (per-tile header CRS EPSG:25830; aggregate confirmed/agree); vertical benchmark check not yet runnable | pending_check | docs/pnoa/research/geodesy/adr.md (T-09, definitive; sections 1-3 incl. gate sentence; citations carried from the ADR: IGN/CNIG classification spec v260320 sections 1.c-1.d http://pnoa.ign.es/resources/archivos/EspTec/Especificaciones_tecnicas_clasificacion-LID3.pdf; PNOA-LiDAR specs table https://pnoa.ign.es/pnoa-lidar/especificaciones-tecnicas; CNIG download page https://pnoa.ign.es/pnoa-lidar/productos-a-descarga; accessed 2026-12-09 per ADR), with file-level evidence from docs/pnoa/research/sources/inspection.md (Vertical reference). |

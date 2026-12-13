<!-- GENERATED from agents/policy/agent_policy.json by scripts/agents/gen_agents.py. Do not edit; change the policy and regenerate. -->
<!-- view-sources: {"docs/pnoa/SPEC.md": "1b9d92658085562d78da4a79e32a8e355985e318162efc896169786eebbbd463", "docs/pnoa/decisions-ledger.yaml": "3dfc98317f180bdd3553c5e50180aa5a83e858f031141d117684f4ea6a89135e"} -->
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
| D-0041 | DTM acceptance and Phase 2 gate (T-15): DTM (linear, 1.0 m, EPSG:25830, orthometric EGM2008-REDNAP, Z preserved, no transform; D-0040) ACCEPTED FOR PILOT with documented limitations, NOT for production. Acceptance thresholds (justified by PNOA 2nd/3rd coverage accuracy): |bias| <= 0.30 m, RMSE <= 0.40 m, p95 |diff| <= 0.60 m, max |diff| <= 1.20 m (or every exceedance traceable to a documented cause), seam mean jump <= 0.20 m and no single seam jump > 1.20 m unexplained; vertical reference must remain verified. Observed DTM vs MDT02: bias +0.306 m, RMSE 0.370 m, p95 0.609 m, max 7.87 m; the 10 worst points are construction/earthwork (one 357 px raised fill/platform cluster, x 323175-323197, y 4228886-4228911, class-6 building points present), not seams (none on a 512/tile boundary) or vegetation. Production stays blocked until the 10 worst points and the MDT02 header/realization are investigated. Phase 2 gate (proposal): DTM accepted for pilot, providers T-30/T-31 may proceed, production still blocked pending T-15 Z benchmark completion (vertex 88051 Pino is not usable as ground control: alt_orto 774.315 m is the base of the pillar on a base block, not terrain; MDT02 realization unconfirmed). T-15 remains in progress until geodesy-specialist confirms or refutes the +0.306 m bias. Vertex 88051 Pino supports the orthometric realization (alt_elip - alt_orto = 828.863 - 774.315 = 54.548 m ~ EGM2008-REDNAP). vertical_reference_status remains verified (D-0032). | pending | pending_check | docs/pnoa/research/geodesy/vertex-088051-pino.md (T-15 part 2: inputs §0 lines 7-12, vertex check lines 27-29, bias lines 33-39, acceptance decision/thresholds lines 41-71, vertical status lines 73-75); docs/pnoa/research/geodesy/t15-part4-worst-points.md (T-15 part 4: worst-points table lines 36-47, classification line 51, seam check lines 53-57); T-15b real run comparison_report_union.json (bias +0.306, RMSE 0.370, p95 0.609, max 7.87 m) as reported in the T-15b row of docs/pnoa/sprint-current.md; D-0032, D-0040. |

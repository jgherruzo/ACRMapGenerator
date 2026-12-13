# T-15 findings: IGN vertex 88051 "Pino" (Espiel) vs PNOA DTM and MDT02

**Owner:** geodesy-specialist. **Task:** T-15 (part 2). **Scope:** Córdoba PNOA LiDAR 3rd coverage (EPSG:25830, orthometric EGM2008-REDNAP), 9 tiles, DTM `dtm.tif` 1.0 m linear (D-0040), route `pilot/espiel_ss4.route.geojson`. **No code changed.**

## 0. Inputs and citations

- Vertex (official): IGN REGENTE 88051 "Pino", Espiel/Córdoba, MTN50 0880. Source: IGN API-Features `https://api-features.ign.es/collections/red_regente/items/88051` (fetched 2026-12-13): `x_etrs89` 324425.312, `y_etrs89` 4229643.118, `alt_elip` 828.863 m, `alt_orto` 774.315 m, `huso` 30, built 1984-06-01. Reseña PDF `https://datos-geodesia.ign.es/Red_Geodesica/Hoja0880/088051.pdf` (downloaded 2026-12-12, `raw/elevation/088051.pdf`). Human context (2026-12-13): `alt_orto` 774.315 m is the **base of the pillar (BP)**, not the top or forced centering; pillar ~1.20 m high, 0.30 m diameter, on a base block up to 3.00 x 1.00 m; monument on the top of the northeastern of the two hills forming the pass of Espiel.
- DTM (extracted, preprocess-lead): at the cell containing the vertex (cell centre 324425.5, 4229643.499) elevation **771.204 m**; 3x3 neighbourhood 771.20-771.27 m.
- LAZ class-2 ground (extracted): within 5 m of the vertex, 307 pts, Z min 770.912, max 771.303, mean 771.117; within 2 m, 39 pts, Z 771.181-771.303, mean 771.233.
- MDT02 comparison (T-15b real run, `comparison_report_union.json`): 2 MDT02 references (2nd coverage 2015-2021, 2 m grid), 9,000,000 valid pixels, **bias +0.306 m**, RMSE 0.370 m, p95 0.609 m, max 7.87 m, corridor-edge offset +0.333 m over 583,928 px; `vertical_reference` both `UNCONFIRMED` in the report (conservative, code-level).
- Product accuracy (official, cited): PNOA-LiDAR specs table `https://pnoa.ign.es/pnoa-lidar/especificaciones-tecnicas` (fetched 2026-12-13): 3rd coverage RMSE Z ≤ 10 cm (point cloud), MDE RMSE Z ≤ 15 cm; classification spec `Especificaciones_tecnicas_clasificacion-LID3.pdf` §f-g-h: MDE RMSEZ ≤ 3 x RMSEZ flight (30 cm), EMAXZ ≤ 2 x RMSEZ in 95% of cases (60 cm), no point error > 1.20 m. MDT02 (2nd coverage) product: MDE RMSE ≤ 25 cm (specs table).
- Vertical reference: D-0032 (verified): orthometric heights, geoid EGM2008-REDNAP, no VLR encoding, no transform applied. Horizontal: EPSG:25830 verified from headers (D-0032/D-0040).

## 1. Vertex vs DTM vs LAZ ground

| Quantity | Value (m) | Source |
|---|---|---|
| Vertex `alt_orto` (base of pillar) | 774.315 | IGN API 88051 |
| DTM at containing cell | 771.204 | extracted |
| LAZ class-2 ground mean (≤5 m) | 771.117 | extracted |
| LAZ class-2 ground mean (≤2 m) | 771.233 | extracted |
| Vertex − DTM | +3.111 | derived |
| Vertex − LAZ mean (≤2 m) | +3.082 | derived |

**Explaining the ~3.1 m:** the vertex elevation is **not** a bare-earth terrain point. It is the base of a ~1.20 m pillar standing on a concrete base block (plan up to 3.00 x 1.00 m) set on the hilltop. The ~3.1 m therefore decomposes into (a) the base block height above the natural ground it sits on (up to ~1 m in the construction, exact height not published in the reseña/API and not measured here) and (b) the fact that the monument occupies a local high point / raised platform on the northeastern hilltop, while the DTM/LAZ sample the terrain surface ~0.4 m away from the pillar axis at ~771.2 m. The 3x3 DTM neighbourhood (771.20-771.27 m) and the LAZ ground scatter (771.18-771.30 m within 2 m) are internally consistent, so the terrain surface around the monument is ~771.2 m and the offset is a **monument/terrain separation**, not a DTM error or a datum offset.

**Is the vertex usable as a Z benchmark for the DTM? No.** `alt_orto` refers to the base of the pillar on a constructed monument, not to the natural ground surface the DTM represents. Using 774.315 m as if it were terrain would imply a ~3.1 m DTM error, which is contradicted by the LAZ ground points (mean 771.233 m within 2 m) and by the DTM cell (771.204 m). The base-block height is not published with enough precision to subtract it and recover a terrain elevation. The vertex **can** be used as (i) a vertical-datum consistency check and (ii) an upper bound / sanity check, but not as a terrain ground-control point.

**Vertical-datum consistency check (supported):** `alt_elip − alt_orto = 828.863 − 774.315 = 54.548 m`. This is the published ellipsoidal–orthometric separation at the vertex. Its magnitude is consistent with the EGM2008-REDNAP geoid undulation over inland southern Spain (tens of metres, positive), which supports the D-0032 conclusion that the product heights are orthometric under EGM2008-REDNAP. It is not, however, a measurement of the geoid grid value at this point (the exact undulation is location-dependent and must come from the official grid, not be assumed), so it supports but does not prove the realization.

## 2. The +0.306 m bias vs MDT02

The DTM is +0.306 m above the MDT02 mosaic (RMSE 0.370 m, p95 0.609 m, max 7.87 m, corridor-edge +0.333 m). Three candidate explanations, none excluded by the available evidence:

1. **Coverage/acquisition difference (plausible, likely dominant).** The DTM is 3rd coverage 2024 (Apr-Sep 2024, NPC02, 5 pts/m², RMSE Z ≤ 10 cm) at 1 m; MDT02 is 2nd coverage 2015-2021 at 2 m (RMSE ≤ 25 cm). Four years separate the acquisitions. Terrain changes over that interval (road/track maintenance, earthworks, erosion/deposition on the rally route corridor, vegetation/ground-class differences) can produce a systematic decimetre offset, and the 2 m MDT02 grid smooths features the 1 m DTM resolves. The bias magnitude (~0.3 m) is comparable to the combined product uncertainties (sqrt(0.30² + 0.25²) ≈ 0.39 m), so it is not distinguishable from acquisition/resolution effects on this evidence alone.
2. **Geoid/vertical-datum difference (possible but less likely).** Both products are published as "Alturas ortométricas", but the MDT02 geoid realization is `UNCONFIRMED` in the reference record (benchmark-references.md §8.2) and may differ from the 3rd-coverage EGM2008-REDNAP realization. A realization mismatch would appear as a spatially uniform offset of exactly this kind. The vertex supports the PNOA 3rd-coverage realization (54.548 m) but no MDT02 value at the vertex was measured, so this cannot be confirmed or ruled out.
3. **Real interpolation/processing bias (possible).** The DTM uses linear interpolation (D-0040; chosen on measured held-out comparison, RMSE 0.538 m vs IDW 0.694 m) over class-2 ground only, at 1 m, while MDT02 is a 2 m product from a different pipeline. A residual interpolation bias of ~0.3 m is within the expected DTM accuracy envelope (MDE RMSEZ ≤ 30 cm).

**Does the vertex confirm or refute the +0.29 m bias? Neither.** The vertex is a monument, not a terrain point, so it cannot be compared directly to either DTM. No MDT02 elevation at the vertex coordinate was extracted in this task, so the vertex cannot arbitrate between the two products. What the vertex does establish is that the PNOA orthometric realization is internally consistent with the published REGENTE separation (54.548 m); it therefore makes a pure geoid-realization cause for the bias less likely but does not exclude it. The bias remains **unresolved** and must be treated as a documented limitation, not as proof of DTM error.

## 3. DTM acceptance decision

**Decision: accepted for pilot use with documented limitations; not accepted for production.**

Justification against the product's stated accuracy (PNOA-LiDAR 3rd coverage, classification spec and specs table):

- Point cloud RMSE Z ≤ 10 cm; derived MDE RMSEZ ≤ 30 cm; EMAXZ ≤ 60 cm in 95% of cases; no point error > 1.20 m.
- MDT02 (independent, 2nd coverage) MDE RMSE ≤ 25 cm.

Comparison outcome vs those limits:

| Metric | Observed | Product/combined limit | Verdict |
|---|---|---|---|
| Bias | +0.306 m | ≤ 0.30 m MDE RMSE (combined uncertainty ≈ 0.39 m) | at limit; unresolved (§2) |
| RMSE | 0.370 m | ≤ 0.30 m single-product; ≈ 0.39 m combined | within combined uncertainty |
| p95 |abs diff| | 0.609 m | ≤ 0.60 m EMAXZ (95%) | marginally over (0.009 m) |
| Max |abs diff| | 7.87 m | ≤ 1.20 m | exceeds; requires outlier investigation |
| Corridor edge | +0.333 m | n/a | consistent with bias |

The RMSE and p95 are within the combined uncertainty of the two products, so the DTM is not demonstrably wrong relative to MDT02. However, the +0.306 m bias is unresolved (§2) and the 7.87 m maximum exceeds the product's 1.20 m per-point limit, so production use is not justified until the worst points are explained.

**Acceptance thresholds for the comparison report (to be applied to future/updated runs):**

- Bias: |bias| ≤ 0.30 m (the PNOA MDE RMSEZ limit). A larger unexplained bias fails.
- RMSE: ≤ 0.40 m (combined uncertainty of PNOA MDE 0.30 m and MDT02 0.25 m, ≈ 0.39 m, rounded to the product's 0.30 m limit with 0.10 m margin).
- p95 |diff|: ≤ 0.60 m (the EMAXZ 95% limit from the classification spec).
- Maximum |diff|: ≤ 1.20 m (the per-point limit from the classification spec), **or** every point above 1.20 m must be traceable to a documented cause (terrain change between 2020 and 2024, water surface, building/bridge, or MDT02 NoData/edge). Unexplained exceedances fail.
- Seam check: mean cell-to-cell jump at tile boundaries ≤ 0.20 m and no single jump > 1.20 m unexplained (the seam report shows max row jump 2.335 m / tile row 1.839 m, mean ~0.16 m; the max must be investigated per the same 1.20 m rule).
- Vertical reference: must remain `verified` (orthometric, EGM2008-REDNAP, D-0032) in the manifest; `unknown` blocks production regardless of numeric results.

**Follow-ups (not done here):** (a) inspect the 10 worst points from T-15b against orthophoto/terrain to classify the 7.87 m maxima; (b) read the MDT02 GeoTIFF header to confirm CRS/resolution/nodata and vertical realization (raster-specialist, per benchmark-references.md §9); (c) obtain an MDT02 value at the vertex coordinate if the tile covers it, to test the geoid-realization hypothesis; (d) human patch to `run_pnoa.sh` to add the `seams` subcommand (external blocker, review-T-15b-r3). Until (a)-(b) are closed, the DTM stays pilot-only.

## 4. Effect on vertical reference status

No change: `vertical_reference_status` remains **verified** (orthometric, EGM2008-REDNAP, D-0032/D-0040). The benchmark consistency check supports the realization (54.548 m separation) but does not constitute an independent measurement of the geoid grid, and the MDT02 realization is unconfirmed. No offset or transform is applied (SPEC 4.2). Production use remains blocked until the follow-ups in §3 are closed, but not by vertical-reference unknown.

# T-15 part 4: DTM vs MDT02 worst points and >2 m differences

Owner: preprocess-lead (T-15 part 4). Data root: ~/data/cordoba_pnoa. No code changed.

## Inputs
- DTM: processed/terrain/dtm.tif (EPSG:25830, 1.0 m, 3000x3000, linear, Z 466.6-771.5 m)
- Reference: raw/elevation/MDT02-ETRS89-HU30-0880-3/4-COB2.tif (2 tiles, 2.0 m, mosaic in memory)
- comparison_report_union.json (bias +0.306 m, RMSE 0.370 m, p95 0.609 m, max 7.872 m, 9,000,000 valid px)
- seam_report.json (verdict: seam detected; max row jump 2.335 m at row 1024, max col jump 2.181 m at col 2048)
- LAZ: raw/laz/PNOA_2024_AND_323-4229_H30_NPC02.LAZ (tile containing the worst cluster)

## Overall >2 m differences
- Pixels with |diff| > 2 m: 10,804 (0.12 % of 9,000,000)
- > 5 m: 498; > 7 m: 18
- Connected components (8-connectivity) of |diff|>2 m: 445
  - size bins: 1 px = 159; 2-10 = 153; 11-50 = 75; 51-200 = 47; >200 = 11
- Seam/tile-boundary correlation:
  - clusters with centroid within 3 cells of a 512-cell seam: 13; within 10 cells: 27
  - clusters within 3 cells of a 1000-cell tile boundary: 6; within 10 cells: 21
  - pixels within 3 cells of a seam: 253 (2.3 % of >2 px); within 10 cells: 844
  - pixels within 3 cells of a tile boundary: 34
- Slope: mean |gradient| of DTM over >2 m pixels = 0.496 m/m vs 0.254 m/m over all valid pixels. High-difference pixels are disproportionately on steeper slopes.
- Spatial distribution (6x6 grid of 500x500 px counts of >2 m pixels):
  row0: 3 0 2 0 0 12
  row1: 66 101 601 14 0 20
  row2: 8 786 6058 954 0 8
  row3: 16 230 364 18 1 126
  row4: 52 29 2 2 5 320
  row5: 0 1 0 3 1002 0
  Concentration: central band (rows 2-3, cols 1-3 and col 5) and bottom-right (row5, col4). No uniform scatter; differences cluster around discrete features.
- Water: no water mask was available; differences do not present as flat, low-elevation sheets. The slope enrichment argues against a pure water/interpolation artifact, but water correlation is UNCONFIRMED.

## 10 worst points
All 10 lie in one connected component (rank 3, 357 px, x 323175-323197, y 4228886-4228911). Coordinates below are DTM pixel centres. DTM/MDT02 elevations in metres.

| # | x | y | DTM | MDT02 | diff | slope (m/m) | c2 | c3 | c4 | c5 | c6 | other | total | z_min | z_max |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 323189.5 | 4228897.499 | 565.348 | 557.476 | 7.872 | 0.528 | 184 | 56 | 34 | 6 | 12 | 10 | 302 | 560.706 | 565.771 |
| 2 | 323189.5 | 4228898.499 | 565.289 | 557.566 | 7.724 | 0.115 | 192 | 57 | 33 | 6 | 3 | 13 | 304 | 560.792 | 565.771 |
| 3 | 323189.5 | 4228899.499 | 565.269 | 557.655 | 7.615 | 0.125 | 198 | 56 | 30 | 4 | 0 | 15 | 303 | 560.832 | 565.771 |
| 4 | 323190.5 | 4228897.499 | 565.345 | 557.740 | 7.605 | 0.294 | 179 | 54 | 42 | 7 | 12 | 9 | 303 | 560.706 | 565.771 |
| 5 | 323190.5 | 4228898.499 | 565.419 | 557.873 | 7.547 | 0.039 | 186 | 54 | 42 | 8 | 2 | 11 | 303 | 560.792 | 565.771 |
| 6 | 323188.5 | 4228898.499 | 565.202 | 557.742 | 7.460 | 0.214 | 183 | 54 | 38 | 6 | 3 | 13 | 297 | 560.792 | 565.771 |
| 7 | 323190.5 | 4228899.499 | 565.395 | 557.951 | 7.444 | 0.103 | 189 | 52 | 35 | 6 | 0 | 15 | 297 | 560.835 | 565.771 |
| 8 | 323189.5 | 4228900.499 | 565.240 | 557.857 | 7.383 | 0.148 | 200 | 53 | 30 | 0 | 0 | 15 | 298 | 560.835 | 565.771 |
| 9 | 323190.5 | 4228896.499 | 564.866 | 557.553 | 7.313 | 0.908 | 166 | 49 | 35 | 5 | 38 | 9 | 302 | 560.706 | 565.754 |
| 10 | 323188.5 | 4228899.499 | 565.149 | 557.877 | 7.272 | 0.101 | 190 | 51 | 40 | 4 | 0 | 16 | 301 | 560.821 | 565.771 |

LAZ counts are within a 5 m radius of each point (classes: 2 ground, 3 low vegetation, 4 medium, 5 high, 6 building; "other" = remaining classes). z_min/z_max are point elevations in that radius.

Classification: construction/earthwork (raised fill/platform). The DTM (ground class only) sits ~7 m above the older MDT02 surface on a ~22x25 m blob; local point cloud shows ~166-200 ground points per 5 m radius (2-3 pts/m2) with 560.7-565.8 m elevations, i.e. a coherent raised surface rather than a single outlier. Class 6 (building) points are present (up to 38 in one radius), indicating a structure on or beside the raised surface. MDT02 is 2nd-coverage (2015-2021), so a newer fill/platform is plausible. Not a seam/edge artifact (see below). Not misclassified vegetation (ground class dominates; vegetation classes are minority and the DTM uses class 2 only). Not water (local relief ~5 m, not a flat low surface).

## Seam / boundary check for the 10 worst points
DTM pixel for the cluster centroid: row ~1101, col ~1189 (0-based). Distances:
- to nearest 512-cell seam: 76-79 rows, 164-166 cols (not on a 512 boundary)
- to nearest 1000-cell tile boundary: 100-103 rows, 188-190 cols (not on a tile boundary)
No worst point falls on a 512-boundary or tile boundary. The seam report's max jumps (2.335 m at row 1024, 2.181 m at col 2048; tile 1.839 m at row 1000) are 65-100+ cells away. The 10 worst points are inside a feature, not a seam. Overall, only 13 of 445 >2 m clusters and 253 of 10,804 >2 m pixels lie within 3 cells of a 512 seam, so seams are a minor contributor.

## Correlation summary
- Steep slopes: yes (mean slope 0.496 vs 0.254).
- Tile/seam boundaries: minor (2.3 % of >2 m pixels within 3 cells of a seam).
- Buildings: partly (class 6 points present in the worst cluster; other clusters unclassified).
- Water: unconfirmed (no water mask).
- Clusters are discrete (445 components, 11 of them >200 px), not a uniform bias, consistent with real features (embankments, buildings, steep cuts) plus the +0.306 m global bias.

## Commands run
- bash scripts/agents/run_pnoa.sh compare (union of 2 MDT02 tiles, --worst 10) -> comparison_report_union.json
- bash scripts/agents/run_pnoa.sh seams -> seam_report.json
- Temporary analysis tests (tests/pnoa/test_tmp_t15_analysis.py, tests/pnoa/test_tmp_t15b.py) run via bash scripts/agents/run_tests.sh pnoa -s -k tmp_t15* to extract counts, clusters and LAZ class counts. These temp files are left in the tree for deletion (rm is deny-listed for agents); human to remove before commit.

## Open questions
- Obtain a water mask / orthophoto check for the central clusters to confirm water vs construction.
- Geodesy: MDT02 vertical realization still UNCONFIRMED; comparison remains pilot-only.
- Human to delete tests/pnoa/test_tmp_t15_analysis.py and tests/pnoa/test_tmp_t15b.py.

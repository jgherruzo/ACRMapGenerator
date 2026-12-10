# PNOA LiDAR tile inspection — T-08

Source: real output of `bash scripts/agents/run_pnoa.sh inspect` only. Nothing inferred, nothing invented. Anything absent from the inspector output is marked UNCONFIRMED.

## Command run

- `bash scripts/agents/run_pnoa.sh inspect` → **exit code 0** (completed; full JSON printed to stdout and logged).
- Runner maps to `python -m pnoa_preprocessor.cli inspect --root <PNOA_DATA_ROOT> --config tools/pnoa_preprocessor/config.local.yaml`.
- Log file: `/home/pepe_/data/cordoba_pnoa/logs/20261210T072900Z-inspect.log` (note: the runner writes logs under the data root's `logs/`, not `docs/pnoa/logs/`; stdout content == log content via `tee`).
- Raw dir inspected: `/home/pepe_/data/cordoba_pnoa/raw/laz` — **9 LAZ files**.
- New header fields in this run: `creation_date`, `gps_time_min`, `gps_time_max` (see "Acquisition date / GPS time (header)").
- Read-only: no writes into the data root; no code/runner/sprint/ledger edits; no commit.

## Per-tile table (EPSG:25830)

| File | Points | LAS ver | PDRF | Scale (x,y,z) | Offset (x,y,z) | minX | maxX | minY | maxY | minZ | maxZ | CRS | CRS src | C1 | C2 | C6 | C9 | Returns 1..7 | Density pts/m² |
|------|--------|---------|------|---------------|----------------|------|------|------|------|------|------|-----|---------|----|----|----|----|--------------|----------------|
| PNOA_2024_AND_322-4228_H30_NPC02.LAZ | 8,843,800 | 1.4 | 8 | 0.001,0.001,0.001 | 330000.0,4582000.0,-0.0 | 322000.0 | 322999.999 | 4227000.0 | 4227999.999 | 471.726 | 674.865 | EPSG:25830 | header | 381,288 | 3,465,829 | 4,546 | — | 6,211,548 / 1,948,259 / 585,661 / 91,288 / 6,760 / 271 / 13 | 8.843818 |
| PNOA_2024_AND_322-4229_H30_NPC02.LAZ | 8,947,464 | 1.4 | 8 | 0.001,0.001,0.001 | 330000.0,4582000.0,-0.0 | 322000.0 | 322999.999 | 4228000.0 | 4228999.999 | 466.567 | 561.864 | EPSG:25830 | header | 320,606 | 3,587,462 | 371,924 | — | 7,646,794 / 1,137,179 / 148,564 / 14,090 / 807 / 30 / — | 8.947482 |
| PNOA_2024_AND_322-4230_H30_NPC02.LAZ | 9,575,536 | 1.4 | 8 | 0.001,0.001,0.001 | 330000.0,4582000.0,-0.0 | 322000.0 | 322999.999 | 4229000.0 | 4229999.999 | 481.962 | 654.114 | EPSG:25830 | header | 355,047 | 3,939,572 | 15,073 | — | 7,528,311 / 1,711,892 / 302,591 / 30,969 / 1,716 / 56 / 1 | 9.575555 |
| PNOA_2024_AND_323-4228_H30_NPC02.LAZ | 7,536,317 | 1.4 | 8 | 0.001,0.001,0.001 | 330000.0,4582000.0,-0.0 | 323000.0 | 323999.999 | 4227000.0 | 4227999.999 | 485.544 | 613.639 | EPSG:25830 | header | 361,431 | 3,290,358 | — | 15,465 | 5,657,933 / 1,521,234 / 315,716 / 38,898 / 2,447 / 87 / 2 | 7.536332 |
| PNOA_2024_AND_323-4229_H30_NPC02.LAZ | 8,576,347 | 1.4 | 8 | 0.001,0.001,0.001 | 330000.0,4582000.0,-0.0 | 323000.0 | 323999.999 | 4228000.0 | 4228999.999 | 487.235 | 726.338 | EPSG:25830 | header | 320,812 | 3,311,063 | 625,069 | — | 7,433,917 / 1,036,958 / 98,568 / 6,584 / 313 / 7 / — | 8.576364 |
| PNOA_2024_AND_323-4230_H30_NPC02.LAZ | 9,616,005 | 1.4 | 8 | 0.001,0.001,0.001 | 330000.0,4582000.0,-0.0 | 323000.0 | 323999.999 | 4229000.0 | 4229999.999 | 549.818 | 754.65 | EPSG:25830 | header | 359,670 | 4,140,838 | 30,392 | — | 7,467,002 / 1,782,220 / 331,887 / 33,049 / 1,781 / 62 / 4 | 9.616024 |
| PNOA_2024_AND_324-4228_H30_NPC02.LAZ | 6,807,011 | 1.4 | 8 | 0.001,0.001,0.001 | 330000.0,4582000.0,-0.0 | 324000.0 | 324999.999 | 4227000.0 | 4227999.999 | 517.812 | 647.689 | EPSG:25830 | header | 369,494 | 3,793,615 | 14,817 | 3,928 | 5,521,389 / 1,088,567 / 177,206 / 18,645 / 1,158 / 44 / 2 | 6.807025 |
| PNOA_2024_AND_324-4229_H30_NPC02.LAZ | 10,131,735 | 1.4 | 8 | 0.001,0.001,0.001 | 330000.0,4582000.0,-0.0 | 324000.0 | 324999.999 | 4228000.0 | 4228999.999 | 571.54 | 737.35 | EPSG:25830 | header | 356,562 | 3,877,165 | 3,997 | 2,638 | 7,631,240 / 2,009,418 / 437,635 / 50,538 / 2,819 / 85 / — | 10.131755 |
| PNOA_2024_AND_324-4230_H30_NPC02.LAZ | 9,609,536 | 1.4 | 8 | 0.001,0.001,0.001 | 330000.0,4582000.0,-0.0 | 324000.0 | 324999.999 | 4229000.0 | 4229999.999 | 638.21 | 778.704 | EPSG:25830 | header | 259,665 | 4,691,091 | 5,703 | 2,116 | 7,487,866 / 1,707,937 / 368,387 / 42,503 / 2,725 / 112 / 6 | 9.609555 |

Legend: C1 = class 1 (unclassified), C2 = class 2 (ground), C6 = class 6 (building), C9 = class 9 (water). "—" = class absent from the tile's classification histogram (count 0). Returns columns are return numbers 1..7 counts; "—" = that return number absent. All tiles: intensity present, RGB present, NIR present, GPS time present. Intensity ranges (min–max): 224–65520 / 240–65520 / 224–65520 / 224–65520 / 208–65520 / 208–65520 / 224–65520 / 208–65520 / 192–65520 (in table row order).

### Full classification histogram per tile (all class codes)

- 322-4228: {1:381288, 2:3465829, 3:1119605, 4:647751, 5:1848768, 6:4546, 7:1317, 12:1372802, 14:595, 15:101, 64:580, 65:618}
- 322-4229: {1:320606, 2:3587462, 3:873754, 4:507040, 5:386179, 6:371924, 7:581, 12:2859940, 14:1964, 15:603, 17:3676, 64:9852, 65:20629, 67:2620, 68:431, 70:203}
- 322-4230: {1:355047, 12:3181580, 17:1567, 2:3939572, 3:810916, 4:674935, 5:592702, 6:15073, 64:86, 65:2504, 68:10, 7:1531, 70:13} — no class 9, no class 15
- 323-4228: {1:361431, 2:3290358, 3:1245344, 4:879475, 5:907080, 7:1372, 9:15465, 12:834510, 14:591, 15:266, 17:313, 64:99, 65:13}
- 323-4229: {1:320812, 2:3311063, 3:785633, 4:477964, 5:196443, 6:625069, 7:1199, 12:2814929, 14:2567, 15:178, 64:10492, 65:29914, 67:68, 70:16}
- 323-4230: {1:359670, 2:4140838, 3:820292, 4:903275, 5:734059, 6:30392, 7:1932, 12:2620903, 14:9, 15:15, 64:655, 65:3965}
- 324-4228: {1:369494, 2:3793615, 3:972791, 4:695511, 5:564465, 6:14817, 7:1092, 9:3928, 12:385300, 14:1809, 15:169, 17:2704, 64:448, 65:855, 68:13}
- 324-4229: {1:356562, 2:3877165, 3:897085, 4:818617, 5:1114786, 6:3997, 7:2445, 9:2638, 12:3056682, 14:10, 15:53, 17:899, 64:138, 65:658}
- 324-4230: {1:259665, 2:4691091, 3:520416, 4:494002, 5:1131911, 6:5703, 7:942, 9:2116, 12:2502845, 64:166, 65:529, 70:150}

Class codes 14, 15, 17, 64, 65, 67, 68, 70 appear in a subset of tiles; their semantics are **UNCONFIRMED** (not confirmed from an authoritative LAS/ASPRS/PNOA class dictionary in this task). Standard classes named here (1 unclassified, 2 ground, 3 low vegetation, 4 medium vegetation, 5 high vegetation, 6 building, 7 low point/noise, 9 water, 12 overlap/reserved) use the common ASPRS mapping; class 12 meaning is not re-verified here.

## Aggregate

- File count: **9**
- Total points: **79,643,751**
- Union bounds (EPSG:25830):
  - X (easting): min 322000.0, max 324999.999 → 322.000–324.999 km
  - Y (northing): min 4227000.0, max 4229999.999 → 4227.000–4229.999 km
  - Z: min 466.567, max 778.704 m
- Distinct CRS list: [EPSG:25830]; all tiles agree (`agree: true`); missing_or_unknown: none.
- Errors reported by inspector: none.

## Acquisition date / GPS time (header)

Per-tile header fields reported by the inspector (`creation_date`, `gps_time_min`, `gps_time_max`, `gps_time_present`). Nothing inferred; no calendar acquisition date is derived from GPS week-seconds and none is invented (the header does not state the GPS epoch).

| File | creation_date | gps_time_min | gps_time_max | gps_time_present |
|------|---------------|--------------|--------------|------------------|
| PNOA_2024_AND_322-4228_H30_NPC02.LAZ | 2025-11-30 | 400847012.1566914 | 400848317.11963224 | true |
| PNOA_2024_AND_322-4229_H30_NPC02.LAZ | 2025-11-30 | 400845927.4524734 | 400847024.9542258 | true |
| PNOA_2024_AND_322-4230_H30_NPC02.LAZ | 2025-11-30 | 400844622.9718332 | 400845939.6894287 | true |
| PNOA_2024_AND_323-4228_H30_NPC02.LAZ | 2025-11-30 | 400846999.63190365 | 400848330.393007 | true |
| PNOA_2024_AND_323-4229_H30_NPC02.LAZ | 2025-11-30 | 400845939.69514155 | 400847012.15788066 | true |
| PNOA_2024_AND_323-4230_H30_NPC02.LAZ | 2025-11-30 | 400844609.9439819 | 400845951.5861401 | true |
| PNOA_2024_AND_324-4228_H30_NPC02.LAZ | 2025-11-30 | 400846986.66264397 | 400848341.83728945 | true |
| PNOA_2024_AND_324-4229_H30_NPC02.LAZ | 2025-11-30 | 400845951.59057087 | 400846999.7097012 | true |
| PNOA_2024_AND_324-4230_H30_NPC02.LAZ | 2025-11-30 | 400844596.96214336 | 400845963.8432543 | true |

- `creation_date` (LAS header creation-date field): **2025-11-30 on all 9 tiles**, identical across the set.
- `gps_time_min` across tiles: **400844596.96214336** (tile 324-4230) to **400848341.83728945** (tile 324-4228).
- `gps_time_present`: **true on all 9 tiles**; every tile reports min/max GPS time.
- Known: header `creation_date` = 2025-11-30 on every tile; GPS time present with min/max on every tile (values above).
- Unknown/not established: whether the header `creation_date` equals the LiDAR acquisition date (a LAS header creation date is not guaranteed to be the acquisition date). GPS time is relative GPS week-seconds; the header does not state the GPS epoch, so no calendar acquisition date is converted here.

## Vertical reference

The inspector output reports, for every tile, `crs: EPSG:25830` with `crs_source: header`. No vertical CRS, no compound CRS, and no header WKT vertical component is reported in the inspection output.

**Vertical reference UNCONFIRMED (no vertical CRS in header).** EPSG:25830 is a horizontal CRS only; it is not inferred as a vertical reference. This feeds T-09 (definitive geodesy ADR), which must establish the vertical datum from an authoritative source before any vertical transformation is considered.

## Classification

- Class 2 (ground) is **present in all 9 tiles** (counts in table above, ranging 3,290,358 to 4,691,091). Confirmed.
- Class 9 (water) present in 4 tiles: 323-4228 (15,465), 324-4228 (3,928), 324-4229 (2,638), 324-4230 (2,116); absent in the other 5.
- Class 6 (building) present in 8 tiles; absent (0) in 323-4228.
- Classes 1, 3, 4, 5, 7 present in all tiles; class 12 present in all tiles. Extended codes 14, 15, 17, 64, 65, 67, 68, 70 appear in a subset (UNCONFIRMED semantics — see above).

## Density

Per-tile density estimate (pts/m²), method: `point_count / ((max_x - min_x) * (max_y - min_y))`; estimate only, edge effects ignored.

| Tile | Density pts/m² | Meets >= 5 pts/m²? |
|------|----------------|--------------------|
| 322-4228 | 8.843818 | yes |
| 322-4229 | 8.947482 | yes |
| 322-4230 | 9.575555 | yes |
| 323-4228 | 7.536332 | yes |
| 323-4229 | 8.576364 | yes |
| 323-4230 | 9.616024 | yes |
| 324-4228 | 6.807025 | yes (minimum) |
| 324-4229 | 10.131755 | yes (maximum) |
| 324-4230 | 9.609555 | yes |

- Min density: **6.807025 pts/m²** (tile 324-4228). Max: 10.131755 pts/m² (tile 324-4229).
- All 9 tiles meet the PNOA product expectation of >= 5 pts/m².
- Caveat: this is an XY-bounding-box (header footprint) estimate, not a measured per-cell density. The header footprint may include empty or overlap area, so the estimate may over- or under-state the true density; treat as indicative only.

## Route coverage (measured)

- Command: `bash scripts/agents/run_pnoa.sh inspect --route pilot/espiel_ss4.route.geojson` → **exit code 0**; log `/home/pepe_/data/cordoba_pnoa/logs/20261209T225639Z-inspect.log`. Rerun with the same command to reproduce.
- Method: route `pilot/espiel_ss4.route.geojson` (EPSG:4326) reprojected with pyproj to the tile CRS (EPSG:25830); `tile_buffer_m = 100` (config default); axis-aligned intersection of the buffered route bbox against each 1 km tile header bounds.
- Route bbox (EPSG:25830): easting 322664.413 – 324751.980 m, northing 4228047.772 – 4229358.492 m.
- Buffered bbox (tile_buffer_m = 100 m): easting 322564.413 – 324851.980 m, northing 4227947.772 – 4229458.492 m.
- Tile union bounds (EPSG:25830): easting 322000.0 – 324999.999 m, northing 4227000.0 – 4229999.999 m.
- Intersecting tiles: 9 — all downloaded LAZ: easting tiles 322/323/324 × northing tiles 4228/4229/4230.
- Verdict: `covered: true`, `gaps_m {west: 0, south: 0, east: 0, north: 0}`.
- Caveat: bbox containment over the 1 km tile grid; it does not prove per-point coverage. Vertical reference is orthometric EGM2008-REDNAP (see `docs/pnoa/research/geodesy/adr.md`).

## UNCONFIRMED items

1. Vertical reference: UNCONFIRMED **from the LAS header** (no vertical CRS, no compound CRS, and no header WKT vertical component is reported; EPSG:25830 is a horizontal CRS only and is not inferred as a vertical reference). The resolved vertical reference (orthometric EGM2008-REDNAP) is documented in the geodesy ADR (`docs/pnoa/research/geodesy/adr.md`, T-09); this item states only that the header itself lacks vertical CRS and does not contradict the ADR. Feeds T-09.
2. Extended classification codes 14, 15, 17, 64, 65, 67, 68, 70 semantics (counts reported as-is).

**Acquisition date / GPS time: removed from UNCONFIRMED.** `creation_date` is present in the header on all 9 tiles (`2025-11-30`), so "acquisition date not reported" no longer applies. What is known vs unknown:
- Known: header `creation_date` = 2025-11-30 on every tile; GPS time present with min/max on every tile (see "Acquisition date / GPS time (header)").
- Unknown: whether header `creation_date` equals the LiDAR acquisition date; GPS time values are relative GPS week-seconds and the header does not state the GPS epoch, so no calendar acquisition date is derived here.

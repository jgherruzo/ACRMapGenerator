# Sprint current

Writer: pnoa-director only. Agents find their row with `grep -n "T-xx" docs/pnoa/sprint-current.md`.
Sprint branch: `pnoa/sprint-0` (created by the human). Delivered rows record `commit: <sha>`.

## Phase 0: Recon (GATE CLOSED by human, 2026-12-08)

| T-id | Owner | Lead | Spec | Files | Acceptance | Status |
| --- | --- | --- | --- | --- | --- | --- |
| T-00 | repo-scout | pnoa-director | 6 | docs/pnoa/recon/recon-notes.md | every spec path marked exists/missing with file:line evidence | done |
| T-01 | qa-lead | pnoa-director | 13.4 | docs/pnoa/verify/baseline.md | collect output recorded; baseline command known | done |
| T-02 | spec-keeper | pnoa-director | 6, 19 | docs/pnoa/implementation-map.md, docs/pnoa/policy-proposals.md, ledger | map cites recon notes; proposals list variable values | done |

Gate decisions (human, 2026-12-08): implementation-map.md approved. Pilot route accepted as pilot exception (<5 km): "SS 4+7 Espiel, Rally Sierra Morena 2026", 4.82 km (N-502a/N-432A), ACR scenario `espiel_ss4`, EPSG:25830; geometry source GPX export Rally-Maps.com (RallyToGPX). DATA_ROOT target `~/data/cordoba_pnoa` (both machines). Recorded in ledger D-0026, D-0027.

## Phase 1: Sources (Part A now, Part B after human download)

Route file: `pilot/espiel_ss4.route.geojson` (EPSG:4326 lon/lat; working CRS EPSG:25830). Tile buffer default 100 m (`tile_buffer_m: 100`, SPEC 11).

Human download (2026-12-08): 9 raw tiles in `raw/laz/` (frozen, SHA256SUMS): `PNOA_2024_AND_{322,323,324}-{4228,4229,4230}_H30_NPC02.LAZ`; year 2024, NPC02, huso 30; filename northing = upper-left corner km. **T-08 must verify the actual LAZ bounds cover the route + 100 m; northing codes look ~2 km north of the route (lat 38.183–38.195 ≈ N 4,226.1–4,227.5 km) — confirm from headers, do not assume.**

| T-id | Owner | Lead | Spec | Files | Acceptance | Status |
| --- | --- | --- | --- | --- | --- | --- |
| T-03 | lidar-data-specialist | pnoa-director | 4, 9, 11 | docs/pnoa/research/sources/tiles.md, docs/pnoa/data-acquisition.md | PNOA product verified; no guessed UTM cells; map-based selection from exact WGS84 bbox; exact tile IDs UNCONFIRMED until read in CNIG viewer at download; manual procedure | review |
| T-04 | geodesy-specialist | pnoa-director | 4 | docs/pnoa/research/geodesy/adr-preliminary.md | PRELIMINARY ADR (officially documented sources only): horizontal EPSG:25830 cited; vertical UNCONFIRMED (EGM08 orthometric vs ETRS89/GRS80 ellipsoidal conflict documented) | done |
| T-11 | spec-keeper | pnoa-director | 6, 12 | docs/pnoa/decisions-ledger.yaml, docs/pnoa/spec-changelog.md | ledger entry D-0028 registers the Phase1/2 reordering with source + pending check; views rebuilt (0 stale) | done |

## Phase 2: Preprocessor (Part B rows pulled forward; run only AFTER the human download)

| T-id | Owner | Lead | Spec | Files | Acceptance | Status |
| --- | --- | --- | --- | --- | --- | --- |
| T-05 | preprocess-lead | pnoa-director | 7, 8 | tools/pnoa_preprocessor/pyproject.toml, src/pnoa_preprocessor/{__init__,config,cli}.py, config.example.yaml, scripts/pnoa/*.py | skeleton written; both probes exit 0 | done (76d9a23; scoped PASS, B-02 KNOWN-008) |
| T-06 | laz-specialist | preprocess-lead | 7, 9 | tools/pnoa_preprocessor/src/pnoa_preprocessor/inspect.py | inspect emits per-tile LAS header (version/PDRF), bounds, scale/offset, CRS from header or UNCONFIRMED, classification histogram, density, counts; real run exit 0 (9 tiles, 79,643,751 pts, EPSG:25830 from headers) | done (76d9a23; scoped PASS, B-02 KNOWN-008) |
| T-07 | test-specialist | preprocess-lead | 13 | tests/pnoa/** | 17 tests (inspect+packaging) incl. D-0016 node id; pnoa PASS; B-01 fixed (importorskip) | done (76d9a23; scoped PASS, B-02 KNOWN-008) |
| T-08 | lidar-data-specialist | pnoa-director | 9 | docs/pnoa/research/sources/inspection.md | inspect exit 0: 9 tiles, 79,643,751 pts, all EPSG:25830 from headers, class 2 present, density 6.81-10.13 pts/m2, vertical UNCONFIRMED; union E 322-325 km, N 4227-4230 km | done |
| T-08b | laz-specialist | preprocess-lead | 9, 11 | tools/pnoa_preprocessor/src/pnoa_preprocessor/inspect.py | `--route` coverage added (pyproj) + tests; real run covered=true, gaps 0; route bbox E 322664.4-324752.0, N 4228047.8-4229358.5; verdict appended to inspection.md | done |
| T-08c | laz-specialist | preprocess-lead | 9 | tools/pnoa_preprocessor/src/pnoa_preprocessor/inspect.py, tests/pnoa/test_inspect.py | creation_date + gps_time_min/max added (chunked); tests green (pnoa 18 passed) | done |
| T-08d | lidar-data-specialist | pnoa-director | 9 | docs/pnoa/research/sources/inspection.md | creation_date 2025-11-30 present on all 9 tiles; GPS week-seconds min/max recorded; calendar acquisition date not derived (epoch unknown) | done |
| T-09 | geodesy-specialist | pnoa-director | 4 | docs/pnoa/research/geodesy/adr.md | definitive ADR: horizontal EPSG:25830 header-confirmed; vertical verified = orthometric, EGM2008-REDNAP, cited IGN/CNIG NPC02 classification spec; in-file vertical CRS absent, benchmark QA pending (SPEC 15) | done |
| T-10 | spec-keeper | pnoa-director | 6, 12 | docs/pnoa/decisions-ledger.yaml | D-0031 tile set, D-0032 CRS+vertical, D-0033 coverage, D-0034 resolutions, D-0035 completes D-0026; views rebuilt (0 stale) | done |
| T-11 | spec-keeper | pnoa-director | 6, 12 | docs/pnoa/decisions-ledger.yaml | D-0028 phase reorder registered; spec-changelog + implementation-map note | done |
| T-15 | geodesy-specialist | pnoa-director | 4, 15 | docs/pnoa/research/geodesy/** | BLOCKING for Phase 2 closure: independent Z benchmark vs official CNIG orthometric MDT or geodetic vertex in area + offset vs Copernicus at corridor edge; completes D-0032 | todo |
| T-16 | raster-specialist | preprocess-lead | 10 | tools/pnoa_preprocessor/src/pnoa_preprocessor/{dtm,dsm,canopy,intensity}.py | Phase 2 raster modules + tests asserting SPEC 11 resolutions; completes D-0034 check; DTM resolution 0.5 vs 1.0 decided from ground-point density | todo |
| T-17 | spec-keeper | pnoa-director | 6, 12 | docs/pnoa/decisions-ledger.yaml | D-0036 licence confirmed by human (FOM/2807/2015, CC BY 4.0 compatible); views rebuilt | done |
| T-12 | preprocess-lead | pnoa-director | 7, 8, 16 | tools/pnoa_preprocessor/pyproject.toml | D-0016 fix applied: deps acr-map-generator (editable path ../..) + laspy + pyyaml; dev pytest>=9.2; uv_build; numpy/pyproj removed | done (76d9a23; scoped PASS, B-02 KNOWN-008) |
| T-13 | code-reviewer | pnoa-director | 7, 16 | docs/pnoa/reviews/** | review T-12 vs D-0016 + ponytail: PASS, no blocking findings (docs/pnoa/reviews/T-12-pyproject.md) | done |
| T-14 | spec-keeper | pnoa-director | 6, 12 | docs/pnoa/decisions-ledger.yaml | D-0029 appends `completes: D-0016` with check `tests/pnoa/test_packaging.py::test_preprocessor_pyproject_isolated`; views rebuilt (0 stale) | done |

## Phase 2: pre-planning (ACR v0.7.0 merge impact)

| T-id | Owner | Lead | Spec | Files | Acceptance | Status |
| --- | --- | --- | --- | --- | --- | --- |
| T-18 | repo-scout | pnoa-director | 6, 19 | docs/pnoa/recon/v0.7.0-impact.md | merge 712fbcc (parents 48d1839,c9cb560): diff first-parent vs merge for core/registry.py, process/pointcloud.py, core/laz.py + locate new terrain step using classified cloud (trees/buildings); state classes/fields ACR now needs from PointCloudProvider and any GridProvider/PointCloudProvider signature change, with file:line evidence | done |
| T-19 | spec-keeper | pnoa-director | 6, 12 | docs/pnoa/implementation-map.md, docs/pnoa/decisions-ledger.yaml | implementation map + ledger updated for v0.7.0 impact (provider contracts/point-cloud fields); views rebuilt if ledger changed | done |

## Blocked / human

| Item | Needed from the human | Status |
| --- | --- | --- |
| Phase 1 data | Download the CNIG NPC02 LAZ tiles intersecting the route + 100 m buffer (see `docs/pnoa/data-acquisition.md`, `docs/pnoa/research/sources/tiles.md` §7) into `$PNOA_DATA_ROOT/raw/laz/` unchanged, then run `bash scripts/agents/setup_data_root.sh --freeze-raw`. | done (2026-12-08) |
| Specialist nesting | Resolved: human set `subagent_depth=2` via migration m002; preprocess-lead now delegates to laz-specialist/test-specialist (no policy task-list change). | done |
| PNOA venv sync | Resolved: `tools/pnoa_preprocessor/uv.lock` created and PNOA_VENV populated; imports (`pnoa_preprocessor`, ACR, laspy, lazrs, numpy, pyproj) ok. | done |
| Test temp space | Plain `run_tests.sh pnoa` fills `/tmp` (tmpfs) -> ENOSPC; `--basetemp` on `$HOME` gives 58 passed. Before `/verify-loop`: clear `/tmp` or set `TMPDIR` to a large filesystem (runner.env is human-owned). | waiting |

Resolved (human, 2026-12-08): DATA_ROOT applied in policy (`variables.DATA_ROOT=~/data/cordoba_pnoa`, `check_policy.py` 0 errors); `scripts/agents/runner.env` exists with `PNOA_DATA_ROOT=$HOME/data/cordoba_pnoa` (gitignored, not readable by me). Pending check for D-0027 (run_pnoa.sh applies it, no /mnt data root) stays a future task row.

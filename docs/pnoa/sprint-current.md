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

| T-id | Owner | Lead | Spec | Files | Acceptance | Status |
| --- | --- | --- | --- | --- | --- | --- |
| T-03 | lidar-data-specialist | pnoa-director | 4, 9, 11 | docs/pnoa/research/sources/tiles.md, docs/pnoa/data-acquisition.md | PNOA product verified; no guessed UTM cells; map-based selection from exact WGS84 bbox; exact tile IDs UNCONFIRMED until read in CNIG viewer at download; manual procedure | review |
| T-04 | geodesy-specialist | pnoa-director | 4 | docs/pnoa/research/geodesy/adr-preliminary.md | PRELIMINARY ADR (officially documented sources only): horizontal EPSG:25830 cited; vertical UNCONFIRMED (EGM08 orthometric vs ETRS89/GRS80 ellipsoidal conflict documented) | done |
| T-11 | spec-keeper | pnoa-director | 6, 12 | docs/pnoa/decisions-ledger.yaml, docs/pnoa/spec-changelog.md | ledger entry D-0028 registers the Phase1/2 reordering with source + pending check; views rebuilt (0 stale) | done |

## Phase 2: Preprocessor (Part B rows pulled forward; run only AFTER the human download)

| T-id | Owner | Lead | Spec | Files | Acceptance | Status |
| --- | --- | --- | --- | --- | --- | --- |
| T-05 | preprocess-lead | pnoa-director | 7, 8 | tools/pnoa_preprocessor/pyproject.toml, src/pnoa_preprocessor/{__init__,config,cli}.py, config.example.yaml, scripts/pnoa/*.py | package importable; `bash scripts/agents/run_pnoa.sh inspect --probe` exit 0; `cli --help` | todo |
| T-06 | laz-specialist | preprocess-lead | 7, 9 | tools/pnoa_preprocessor/src/pnoa_preprocessor/inspect.py | inspect reports CRS, vertical ref, classification, density, counts; UNCONFIRMED never invented | todo |
| T-07 | test-specialist | preprocess-lead | 13 | tests/pnoa/** | inspect tests on synthetic fixtures; run via `run_tests.sh pnoa`, green | todo |
| T-08 | lidar-data-specialist | pnoa-director | 9 | docs/pnoa/research/sources/inspection.md | run `run_pnoa.sh inspect` on raw tiles; summary of metadata/CRS/vertical/classification/density | todo |
| T-09 | geodesy-specialist | pnoa-director | 4 | docs/pnoa/research/geodesy/adr.md | definitive ADR with cited sources; vertical status verified or unknown | todo |
| T-10 | spec-keeper | pnoa-director | 6, 12 | docs/pnoa/decisions-ledger.yaml | ledger entries: tile set, coverage, CRS, vertical reference status, target resolution policy | todo |

## Blocked / human

| Item | Needed from the human | Status |
| --- | --- | --- |
| Phase 1 data | Download the CNIG NPC02 LAZ tiles intersecting the route + 100 m buffer (see `docs/pnoa/data-acquisition.md`, `docs/pnoa/research/sources/tiles.md` §7) into `$PNOA_DATA_ROOT/raw/laz/` unchanged, then run `bash scripts/agents/setup_data_root.sh --freeze-raw`. | waiting (T-03 list ready; download now) |

Resolved (human, 2026-12-08): DATA_ROOT applied in policy (`variables.DATA_ROOT=~/data/cordoba_pnoa`, `check_policy.py` 0 errors); `scripts/agents/runner.env` exists with `PNOA_DATA_ROOT=$HOME/data/cordoba_pnoa` (gitignored, not readable by me). Pending check for D-0027 (run_pnoa.sh applies it, no /mnt data root) stays a future task row.

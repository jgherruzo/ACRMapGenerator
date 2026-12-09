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
| T-05 | preprocess-lead | pnoa-director | 7, 8 | tools/pnoa_preprocessor/pyproject.toml, src/pnoa_preprocessor/{__init__,config,cli}.py, config.example.yaml, scripts/pnoa/*.py | skeleton written; both probes exit 0; real run blocked by missing uv.lock/PNOA_VENV (see Blocked) | review |
| T-06 | laz-specialist | preprocess-lead | 7, 9 | tools/pnoa_preprocessor/src/pnoa_preprocessor/inspect.py | inspect emits per-tile LAS header (version/PDRF), bounds, scale/offset, CRS from header or UNCONFIRMED, classification histogram, density, counts | blocked: nesting |
| T-07 | test-specialist | preprocess-lead | 13 | tests/pnoa/** | inspect tests on synthetic LAS/LAZ fixtures; create `tests/pnoa/test_packaging.py::test_preprocessor_pyproject_isolated` (D-0016 check asserting the T-12 pyproject layout); `run_tests.sh pnoa` green | blocked: nesting |
| T-08 | lidar-data-specialist | pnoa-director | 9 | docs/pnoa/research/sources/inspection.md | run `run_pnoa.sh inspect` on raw tiles; summary of metadata/CRS/vertical/classification/density | todo |
| T-09 | geodesy-specialist | pnoa-director | 4 | docs/pnoa/research/geodesy/adr.md | definitive ADR with cited sources; vertical status verified or unknown | todo |
| T-10 | spec-keeper | pnoa-director | 6, 12 | docs/pnoa/decisions-ledger.yaml | ledger entries: tile set, coverage, CRS, vertical reference status, target resolution policy | todo |
| T-12 | preprocess-lead | pnoa-director | 7, 8, 16 | tools/pnoa_preprocessor/pyproject.toml | D-0016 fix applied: deps acr-map-generator (editable path ../..) + laspy + pyyaml; dev pytest>=9.2; uv_build; numpy/pyproj removed | review |
| T-13 | code-reviewer | pnoa-director | 7, 16 | docs/pnoa/reviews/** | review T-12 vs D-0016 + ponytail: PASS, no blocking findings (docs/pnoa/reviews/T-12-pyproject.md) | done |
| T-14 | spec-keeper | pnoa-director | 6, 12 | docs/pnoa/decisions-ledger.yaml | D-0029 appends `completes: D-0016` with check `tests/pnoa/test_packaging.py::test_preprocessor_pyproject_isolated`; views rebuilt (0 stale) | done |

## Blocked / human

| Item | Needed from the human | Status |
| --- | --- | --- |
| Phase 1 data | Download the CNIG NPC02 LAZ tiles intersecting the route + 100 m buffer (see `docs/pnoa/data-acquisition.md`, `docs/pnoa/research/sources/tiles.md` §7) into `$PNOA_DATA_ROOT/raw/laz/` unchanged, then run `bash scripts/agents/setup_data_root.sh --freeze-raw`. | done (2026-12-08) |
| Specialist nesting | Decision: director calls specialists. Edit `agents/policy/agent_policy.json` → `pnoa-director.task`, add `laz-specialist` and `test-specialist`; run `python3 scripts/agents/gen_agents.py`; reload the OpenCode session (task allowlist loads at start). `subagent_depth` is not used. | blocked (T-06/T-07) |
| PNOA venv sync | Ready now (T-12 pyproject + D-0016 check done). Create `tools/pnoa_preprocessor/uv.lock` and populate PNOA_VENV: source runner.env then `UV_PROJECT_ENVIRONMENT="$PNOA_VENV" uv sync --project tools/pnoa_preprocessor` (human-only; agents may not run uv). Then `run_tests.sh pnoa` and `run_pnoa.sh inspect` can run. | waiting on human (run now) |

Resolved (human, 2026-12-08): DATA_ROOT applied in policy (`variables.DATA_ROOT=~/data/cordoba_pnoa`, `check_policy.py` 0 errors); `scripts/agents/runner.env` exists with `PNOA_DATA_ROOT=$HOME/data/cordoba_pnoa` (gitignored, not readable by me). Pending check for D-0027 (run_pnoa.sh applies it, no /mnt data root) stays a future task row.

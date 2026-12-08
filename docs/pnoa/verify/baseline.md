# PNOA baseline (T-01, Phase 0)

**Date:** 2026-12-08  
**Owner:** qa-lead  
**Task:** T-01 (Phase 0) — baseline test inventory / collection  
**Scope:** collection only. **No full test run was executed in this task.** No `unit` run was executed.

## Command (only command run)

```
bash scripts/agents/run_tests.sh collect
```

- **Exit code:** 0
- **Result summary:** `338 tests collected in 7.08s`
- **Collection errors:** none observed
- **Collection warnings:** none observed in the captured output
- **Skipped-at-collection:** none (collection completed; skip markers, if any, are evaluated at run time)

## Collected test count

- **Total collected:** 338 tests
- **Test modules collected:** 36 files (`tests/agents/test_team_policy.py` + 35 `tests/test_*.py` modules)

## Inventory by area (derived from collected node IDs)

Total is authoritative from `pytest --collect-only -q` (338). Per-module counts below are derived from the collected node listing.

| Area | Module(s) | Collected tests |
|---|---|---:|
| Agent/team policy (governance) | `tests/agents/test_team_policy.py` | 30 |
| Aerials / imagery providers | `tests/test_aerials.py` | 14 |
| Build / job pipeline | `tests/test_builds.py` | 8 |
| Codriver | `tests/test_codriver.py` | 2 |
| Copernicus DEM | `tests/test_copernicus_dem.py` | 3 |
| CRS / coordinate systems | `tests/test_crs.py` | 32 |
| Draw / route drawing | `tests/test_draw.py` | 1 |
| Estonia Maa- ja Ruumiamet | `tests/test_estonia_maaruum.py` | 4 |
| Fetch / data fetching | `tests/test_fetch.py` | 6 |
| Geometry / mesh | `tests/test_geometry.py` | 7 |
| Ground bake / DDS textures | `tests/test_ground_bake.py` | 6 |
| GUI files / web cache | `tests/test_gui_files.py` | 4 |
| ICGC MET (Catalonia lidar) | `tests/test_icgc_met.py` | 2 |
| Install / ACR integration | `tests/test_install.py` | 38 |
| Junctions / side roads | `tests/test_junctions.py` | 7 |
| Overlay | `tests/test_overlay.py` | 1 |
| Overpass | `tests/test_overpass.py` | 2 |
| Pacenotes | `tests/test_pacenotes.py` | 21 |
| Places | `tests/test_places.py` | 2 |
| Project / workspace | `tests/test_project.py` | 28 |
| Provider registry | `tests/test_registry.py` | 4 |
| Road edges | `tests/test_road_edges.py` | 5 |
| Road evidence | `tests/test_road_evidence.py` | 5 |
| Route import | `tests/test_route_import.py` | 10 |
| Route store | `tests/test_route_store.py` | 7 |
| Satellite tiles | `tests/test_satellite.py` | 9 |
| Sentinel-2 | `tests/test_sentinel2.py` | 2 |
| Session / stage editing | `tests/test_session.py` | 24 |
| Speech | `tests/test_speech.py` | 4 |
| Stage schema/model | `tests/test_stage.py` | 14 |
| Surface classification | `tests/test_surface.py` | 2 |
| Trace / GPX-KML-GeoJSON | `tests/test_trace.py` | 26 |
| TTS | `tests/test_tts.py` | 3 |
| Wales lidar | `tests/test_wales_lidar.py` | 1 |
| Warp / raster grid | `tests/test_warp.py` | 4 |
| **Total** | **36 modules** | **338** |

## Markers observed

- **pytest built-in markers used in source:** `@pytest.mark.parametrize` (seen in `test_aerials.py`, `test_crs.py`, `test_install.py`, `test_trace.py`), `@pytest.mark.skipif` (seen in `test_project.py`, OS-gated: `os.name != "nt"`).
- **No custom project markers observed** in collected node IDs (no `integration`, `slow`, `network`, `pnoa` markers visible). This matches recon note (T-00): "no integration/slow markers exist".
- **Implication (from recon, not re-verified by run):** full suite may include network-dependent tests; cannot be assumed cheap/safe.

## Presence of `tests/pnoa/` and `tests/agents/`

- **`tests/pnoa/`:** does **not** exist (no directory). No PNOA tests collected.
- **`tests/agents/`:** exists and contains `test_team_policy.py` (plus `__pycache__`). **Yes, collected:** 29 tests from `tests/agents/test_team_policy.py` are included in the 338 total.

## Baseline command for later (deferred)

- **Known baseline command (full suite):** `bash scripts/agents/run_tests.sh full`
- **Status:** **DEFERRED to `/verify-loop`** (qa-lead only). Not run in T-01.
- **Reason (per T-00 recon / task instruction):** full run not confirmed cheap (~35 test modules, no integration/slow markers, some tests may hit network, `TEST_TIMEOUT=1800s`). T-01 records inventory/baseline via `collect` only.

## Acceptance check (T-01)

- [x] `docs/pnoa/verify/baseline.md` records the `collect` output (counts + exit code).
- [x] Baseline command for later is stated (`bash scripts/agents/run_tests.sh full`, deferred to `/verify-loop`).
- [x] No full/unit run claimed.

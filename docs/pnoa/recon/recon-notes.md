# Repository reconnaissance (Phase 0, T-00)

Mapping from SPEC.md section 6 / section 19 to the real ACRMapGenerator repository.
Read-only on source; no code changes. Every spec path/interface is marked EXISTS or MISSING
with `file:line` evidence. Anything not confirmed is marked UNCONFIRMED.

Source tree: `/mnt/c/Users/Pepe_/Documents/python script/ACRMap` (repo root). Python package:
`src/acr_map_generator/`. Tests: `tests/`. Agent runners: `scripts/agents/`.

---

## 1. Repository tree and packaging

### pyproject.toml
File: `pyproject.toml`

| Item | Value (file:line) |
|---|---|
| Project name | `acr-map-generator` (pyproject.toml:1) |
| Version | `0.6.0` (pyproject.toml:3) |
| `requires-python` | `>=3.12` (pyproject.toml:9) |
| License | `MIT OR Apache-2.0` (pyproject.toml:10-11) |
| Console script | `acr-map-generator = "acr_map_generator:main"` (pyproject.toml:34) |
| GUI script | `acr-map-generator-gui = "acr_map_generator.gui.app:main"` (pyproject.toml:37) |
| Build backend | `uv_build>=0.12.17,<0.13.0` (pyproject.toml:48-49) |
| Test paths | `testpaths = ["tests"]` (pyproject.toml:66) |
| Ruff line length | 120, target py312 (pyproject.toml:58-59) |
| Core dependencies | lazrs, matplotlib, numpy, platformdirs, pydantic, pyproj, rasterio, requests, scipy, tzdata (pyproject.toml:17-28) |
| Dev dependencies | pytest>=9.2.0, ruff>=0.17.5 (pyproject.toml:53-54) |
| Optional `gui` deps | pywebview, send2trash, piper-tts (pyproject.toml:40-45) |

### .python-version
File: `.python-version` line 1: `3.12`

### uv.lock
File: `uv.lock` EXISTS at repo root (not read in full; lockfile present alongside pyproject.toml).

### Package layout
`src/acr_map_generator/` contains: `__init__.py`, `builds.py`, `cli.py`, `codriver.py`, `core/`, `export/`, `gui/`, `install.py`, `pipeline.py`, `preview.py`, `session.py`, `sources/`, `tts.py`.

Key subpackages:
- `core/` — area, borders, copc, crs, laz, manifest, raster, registry, stage, warp, ... (25 modules)
- `sources/<kind>/` — terrain, canopy, pointcloud, imagery, roads (one module per provider, self-registering)
- `process/` — corridor, canopy, pointcloud, centreline, imagery, junctions, route, surface, vista, ... (13 modules)
- `export/` — stage_ir.py (Stage IR v2, 607 lines), terrain_mesh.py, vista.py, ground_bake.py, package.py, ...

### How tests run
File: `scripts/agents/run_tests.sh`

| Subcommand | Behavior (file:line) |
|---|---|
| `collect` | `pytest --collect-only -q` (run_tests.sh:22) |
| `unit` | `pytest -q tests/pnoa tests/agents -m "not integration and not slow"` (run_tests.sh:23) |
| `pnoa` | `pytest -q tests/pnoa tests/agents` (run_tests.sh:24) |
| `full` | `pytest -q` over whole repository suite (run_tests.sh:25) |
| `--probe` | permission probe, exit 0, run nothing (run_tests.sh:17) |

Runners use Linux venvs outside `/mnt` (`ACR_VENV`, `PNOA_VENV` in `scripts/agents/runner.env`), a global flock, and a timeout (default 1800 s for tests). The human must copy `runner.env.example` to `runner.env` and fill it (runner.env is gitignored). `run_acr.sh` has separate `pipeline` and `build` subcommands; `ACR_PIPELINE_CMD` and `ACR_BUILD_CMD` are currently empty → BLOCKED until the human configures them after /recon (run_acr.sh:22-28).

---

## 2. Spec-guessed paths (SPEC section 6, list at lines 256-263)

All 8 paths/classes named in SPEC section 6 were verified against the real repo:

| Spec path (SPEC:256-263) | Real file | EXISTS / MISSING | Notes |
|---|---|---|---|
| `src/acr_map_generator/sources/terrain/` | `src/acr_map_generator/sources/terrain/` | EXISTS | Directory with `__init__.py`, `copernicus_dem.py`, `estonia_maaruum.py`, `icgc_met.py`, `ign_lidarhd.py`, `wales_lidar.py` |
| `src/acr_map_generator/sources/canopy/` | `src/acr_map_generator/sources/canopy/` | EXISTS | Directory with `__init__.py`, `estonia_maaruum.py`, `ign_lidarhd_mnh.py`, `wales_lidar.py` |
| `src/acr_map_generator/sources/pointcloud/` | `src/acr_map_generator/sources/pointcloud/` | EXISTS | Directory with `__init__.py`, `estonia_maaruum.py`, `ign_lidarhd_copc.py` |
| `src/acr_map_generator/core/registry.py` | `src/acr_map_generator/core/registry.py` | EXISTS | 254 lines; Provider protocol, GridProvider, PointCloudProvider, ImageryProvider, register/select |
| `src/acr_map_generator/core/laz.py` | `src/acr_map_generator/core/laz.py` | EXISTS | 83 lines; whole-file LAZ/LAS reader (formats 0-10) |
| `src/acr_map_generator/process/corridor.py` | `src/acr_map_generator/process/corridor.py` | EXISTS | 101 lines; 0.5 m DTM corridor tiles around the route |
| `src/acr_map_generator/process/pointcloud.py` | `src/acr_map_generator/process/pointcloud.py` | EXISTS | 162 lines; ground-return intensity sampling along the route |
| `src/acr_map_generator/process/canopy.py` | `src/acr_map_generator/process/canopy.py` | EXISTS | 85 lines; canopy height tiles along the route |

No spec-guessed path is MISSING. The convention is: one module per provider under `sources/<kind>/<id>.py`, self-registering via `register(...)` at module level, imported in `sources/<kind>/__init__.py`.

---

## 3. Provider contracts (terrain, canopy, point-cloud)

All three provider protocols live in `src/acr_map_generator/core/registry.py`.

### Data kinds (registry.py:26)
`KINDS = ("terrain", "roads", "imagery", "canopy", "pointcloud")` — `canopy` and `pointcloud` are already registered kinds. No new `KINDS` entry is needed for the Córdoba providers.

### Base `Provider` protocol (registry.py:125-134)
```python
class Provider(Protocol):
    info: SourceInfo
    def covers(self, area: Area) -> bool: ...   # registry.py:128-130
    def fetch(self, area: Area, out_dir: Path) -> Path: ...   # registry.py:132-134
```

### `SourceInfo` (registry.py:74-122)
Fields used by providers: `id`, `kind`, `title`, `coverage`, `licence`, `attribution`, `url`, `country`, `envelope` (WGS84 bbox or None for worldwide), `region`, `crs`, `density`, `res`, `map_layers`. The `covers()` method (registry.py:112-122) checks CRS match, envelope containment, and border containment via `core/borders.py`.

### GridProvider — terrain and canopy (registry.py:142-150)
```python
class GridProvider(Provider, Protocol):
    def fetch_bbox(self, bbox, res, out, crs, quiet=True) -> Path: ...  # registry.py:145-149
```
Returns a float32 GeoTIFF grid over a bbox (minx,miny,maxx,maxy) at `res` m in `crs`, nodata where the source has none. Called tile-by-tile by corridor/vista/canopy steps. Both terrain and canopy providers implement this.

Canopy providers existing: `sources/canopy/ign_lidarhd_mnh.py` (France, id `ign_lidarhd_mnh`), `sources/canopy/estonia_maaruum.py`, `sources/canopy/wales_lidar.py`. Registered in `sources/canopy/__init__.py:2-3`.

### PointCloudProvider — point cloud (registry.py:153-163)
```python
class PointCloudProvider(Provider, Protocol):
    def tiles(self, bbox, cache) -> list[dict]: ...            # registry.py:156-158
    def read_near(self, tile_url, pts, band, cache) -> (Points, dict): ...  # registry.py:160-163
```
`tiles()` lists files over a bbox (may cache under `cache/`). `read_near()` returns points within `band` m of a line sample, plus a cost dict (`chunks`, `requests`, `bytes`, `cached`). Existing point-cloud provider: `sources/pointcloud/ign_lidarhd_copc.py` (France COPC, id `ign_lidarhd_copc`, density=10.0). Registered in `sources/pointcloud/__init__.py:2-3`.

### `Points` structure (core/copc.py:49-57)
Shared point structure used by both `core/laz.py` and `core/copc.py`:
```python
@dataclass
class Points:
    x: np.ndarray
    y: np.ndarray
    z: np.ndarray
    intensity: np.ndarray
    classification: np.ndarray   # ASPRS: 2 = ground (copc.py:30, GROUND = 2)
    last_return: np.ndarray      # bool
```
Fields: x, y, z (scaled+offset to world coords), intensity (uint16), classification (uint8, ASPRS), last_return (bool). Return number / number-of-returns are consumed internally to derive `last_return` (laz.py:69-82, copc.py:213-221) but are not exposed as separate fields.

### ImageryProvider (registry.py:166-171) — for completeness
```python
class ImageryProvider(Provider, Protocol):
    def fetch_jpeg(self, bbox, px, crs) -> bytes: ...  # registry.py:169-171
```

### Provider registration and selection (registry.py:174-248)
- `register(provider)` (registry.py:179-184): stores in `_REGISTRY[kind][provider.info.id]`. Raises `ValueError` if kind not in `KINDS`.
- `_load()` (registry.py:187-195): imports `..sources` once (thread-safe), which imports all `sources/<kind>/__init__.py` modules → each provider module calls `register(...)` at import time.
- `providers(kind=None)` (registry.py:198-203): returns all providers, sorted so those **with an envelope** (national services) come before those without (worldwide fallbacks), each group in registration/import order.
- `get(kind, provider_id)` (registry.py:206-212): explicit lookup by id.
- `select(kind, area, provider_id=None)` (registry.py:215-226): explicit id (CLI) > area `[sources]` entry > first registered provider that `covers(area)`. Raises `LookupError` if none covers.
- `native_crs(lon, lat)` (registry.py:237-240): first terrain provider with a `crs` whose `contains()` matches, else UTM.
- `country_at(lon, lat)` (registry.py:243-248): ISO country of first national provider covering the point.
- `module_file(provider)` (registry.py:251-254): provider's source file relative to package, e.g. `sources/pointcloud/ign_lidarhd_copc.py`.

Stage-file provider pinning: `[terrain] sources = {terrain = "..."}` in the stage TOML (architecture.md:119). `Area.sources` dict (core/area.py:25) holds explicit per-kind provider ids.

### Selection order for terrain (observed)
`src/acr_map_generator/sources/terrain/__init__.py:4` imports `copernicus_dem, estonia_maaruum, icgc_met, ign_lidarhd, wales_lidar`. `providers()` sorts envelope-first, so `copernicus_dem30` (no envelope, worldwide) sorts last among terrain providers regardless of import order (verified by test at `tests/test_copernicus_dem.py:20-21`).

---

## 4. Canopy provider (only if existing)

Canopy kind EXISTS (KINDS includes "canopy" at registry.py:26). Existing canopy providers:
- `sources/canopy/ign_lidarhd_mnh.py` — IGN LiDAR HD MNH canopy height (France, 50 cm), id `ign_lidarhd_mnh`, GridProvider.fetch_bbox (lines 36-39), wraps `IgnLidarHD().fetch_bbox(..., layer=LAYER)`.
- `sources/canopy/estonia_maaruum.py` — Estonia nDSM canopy.
- `sources/canopy/wales_lidar.py` — Wales DSM-DTM canopy.

No Spain/PNOA canopy provider exists. Canopy processing step: `process/canopy.py` (fetch_canopy, lines 45-85; covered_along helper lines 28-42). RES=1.0 m, TILE=256 m, BUFFER=25 m (lines 16-19).

Per SPEC 10.2 / 19 Phase 3: "Implement canopy provider only if required by the existing ACR workflow." For Córdoba this is a decision for the human; no canopy product is assumed to exist yet.

---

## 5. Existing LAZ reader and point structure

### Whole-file LAZ/LAS reader: `src/acr_map_generator/core/laz.py` (83 lines)
- Supports LAS 1.2-1.4, point formats 0-10 (laz.py:5).
- Reads fields X, Y, Z, intensity, returns, classification (laz.py:21-32, `_dtype()`). Formats 6-10 have classification at offset 16; formats 0-5 at offset 15 (with `& 0x1F` mask at laz.py:75).
- `read(path: Path) -> Points` (laz.py:35-83): decompresses LAZ via `lazrs.LasZipDecompressor` in batches of 50_000 (laz.py:18, 63-64), applies scale/offset, returns `Points` (x, y, z, intensity, classification, last_return).
- Raises `ValueError` if not LASF magic (laz.py:38) or if compressed without laszip record (laz.py:57).

### COPC reader (indexed, HTTP range): `src/acr_map_generator/core/copc.py` (224 lines)
- `Reader.get(url, cache, rng, params, store)` (copc.py:105-130): GET with byte ranges, `User-Agent: acr-map-generator/0.1` (copc.py:113), rate-limited by `gap` seconds between requests, retries on 429, caches to disk.
- `Reader.read_near(url, pts, band, cache) -> (Points, dict)` (copc.py:161-224): reads COPC header/VLR, walks the octree, selects chunks within `band` m of points, decompresses via `lazrs.decompress_points_with_chunk_table`, returns `Points` + cost dict. Requires point format 6-10 (copc.py:169-170).
- `Points.concat(parts)` (copc.py:58-63).

### Supported point formats and fields
| Source | Formats | Fields | CRS handling |
|---|---|---|---|
| `core/laz.py` (whole file) | 0-10 | X,Y,Z,intensity,returns,classification | Scale/offset from header; no reprojection |
| `core/copc.py` (COPC over HTTP) | 6-10 | X,Y,Z,intensity,returns,classification (first 30 bytes) | Scale/offset from header; points in file's CRS |

Both require `lazrs` (pyproject.toml:18). No PDAL dependency in the core app. Reuse guidance (SPEC 10.3): the Córdoba point-cloud provider should reuse `core/laz.py` for non-indexed LAZ and `core/copc.Reader` for COPC.

---

## 6. Corridor, terrain tile, point-cloud sampling and intensity code paths

### Corridor / fine terrain tiles: `src/acr_map_generator/process/corridor.py` (101 lines)
- `FINE_RES = 0.5` m, `TILE = 256.0` m, `BUFFER = 60.0` m either side of centreline, `OVERLAP = 2.0` m (lines 19-22).
- `route_tiles(line, buffer, tile)` (lines 25-33): grid tiles touched by the line sampled every 10 m, buffered.
- `fetch_corridor(stage, res=FINE_RES)` (lines 52-100): selects terrain provider via `registry.select("terrain", area)` (line 61), requires `fetch_bbox` (line 62-63), writes `tile_{ix}_{iy}.tif` into `<area>/terrain_fine/`, writes `index.json`, calls `manifest.record(..., kind="terrain_fine")` (line 100). Tiles fetched around the *reach* (not the centreline) plus side roads.

### Terrain loading (base + fine overlay): `src/acr_map_generator/core/raster.py` (147 lines)
- `load_terrain(area)` (lines 100-114): base DTM layer from manifest + fine corridor `terrain_fine` tiles layered on top via `LayeredRaster` (sample takes overlay where it covers).
- `load_tiles(area, kind)` (lines 137-147): tiled layer (e.g. canopy) or None if not fetched; `TiledRaster.sample()` is NaN where no tile covers.

### Point-cloud sampling / intensity: `src/acr_map_generator/process/pointcloud.py` (162 lines)
- `RES = 0.5` m (dense, >=8 pts/m²), `SPARSE_RES = 1.0` m, `DENSE = 8.0` pts/m², `TILE = 256.0` m, `BAND = 20.0` m, `STEP = 2.0` m (lines 31-36).
- `cell_size(density)` (lines 66-69): returns SPARSE_RES if 0 < density < DENSE else RES.
- `fetch_pointcloud(stage)` (lines 72-162): `registry.select("pointcloud", area)` (line 74), `provider.tiles(bbox, cache)` (line 91), `provider.read_near(t["url"], near, BAND, cache)` (line 93), filters `classification == 2 & last_return` (line 99), writes `int_{ix}_{iy}.tif` mean-intensity tiles on the corridor grid (lines 115-145), records `index.json` with stats + cost (lines 147-160), `manifest.record(..., extra=stats)` (line 160). Raw responses cached in `<stage>/build/pointcloud/cache/` (pointcloud.py:11-12).

### What providers must feed
- Terrain provider: `fetch_bbox(bbox, res, out, crs)` returning float32 GeoTIFF (GridProvider).
- Canopy provider: same `fetch_bbox` contract (GridProvider).
- Point-cloud provider: `tiles(bbox, cache)` + `read_near(tile_url, pts, band, cache)` returning `Points` (PointCloudProvider).

---

## 7. Existing PNOA-MA imagery support and attribution

PNOA-MA imagery EXISTS for Spain. File: `src/acr_map_generator/sources/imagery/aerials.py`

- `es_pnoa` row (aerials.py:64-70):
  - id: `es_pnoa`, name: "PNOA aerial (Spain)", title: "IGN PNOA-MA (Spain, 25 cm)", country: `ES`
  - URL: `https://tms-pnoa-ma.idee.es/1.0.0/pnoa-ma/{z}/{x}/{y}.jpeg` (aerials.py:66)
  - Licence: `CC BY 4.0 (scne.es)` (aerials.py:67), info URL: IGN licence PDF (aerials.py:68)
  - Attribution: `PNOA-MA CC BY 4.0 scne.es` (aerials.py:67); credit for built stages: `Obra derivada de PNOA-MA CC BY 4.0 scne.es` (aerials.py:69)
  - `res = 0.25` m/px, `max_zoom = 19`, `scheme = "tms"` (aerials.py:67-69)
- Registered as `TileImagery` provider via `for _row in AERIALS: register(TileImagery(_row))` (aerials.py:248-249). The `SourceInfo.envelope` comes from `borders.bounds(border)` where border = country `ES` (aerials.py:137).
- `docs/data-sources.md:62` confirms: Spain | IGN PNOA-MA (TMS) | 25 cm | CC BY 4.0 scne.es | "PNOA-MA CC BY 4.0 scne.es; in built stages 'Obra derivada de PNOA-MA ...'".

This is an imagery (web map tile) provider, **not** a LiDAR terrain/point-cloud provider. It fetches JPEG tiles around the route (`process/imagery.py`) and warps them to the stage CRS. It does not supply terrain, canopy, or point-cloud data for Córdoba.

Other imagery providers: `sources/imagery/ign_bdortho.py` (IGN BD ORTHO, France only), `sources/imagery/sentinel2.py` (worldwide fallback, 10 m, id UNCONFIRMED but referenced in sources/imagery/__init__.py:2).

---

## 8. Manifest/provenance and cache mechanisms

### Manifest: `src/acr_map_generator/core/manifest.py` (132 lines)
- `record(area, provider, file, kind=None, extra=None)` (lines 76-93): writes `<stage>/build/manifest.json` layer entry with `provider` (info.id), `title`, `file` (relative to data_dir), `licence`, `attribution` (dated), `url`, `crs`, `bbox_wgs84`, `fetched_at`, plus `extra`.
- `record_derived(area, kind, file, *, inputs, osm_derived, stats=None)` (lines 96-120): for layers computed from other layers (no provider); `osm_derived` flag marks ODbL derivative geometry that must not be exported.
- `layer_path(area, kind) -> Path | None` (lines 123-128): resolves a layer's file from the manifest; returns None if missing.
- `made_by(area, layer)` (lines 56-58): provider id that made a layer.
- `drop_other_source(area, layer, provider_id, files)` (lines 61-68): deletes a layer's files when a different provider made them (prevents mixing sources).
- `attributions(area)` (lines 131-132): sorted unique attribution strings.

### Pipeline fingerprints: `src/acr_map_generator/pipeline.py` (662 lines)
- `Step(name, deps, params)` dataclass (lines 37-40). Fingerprint hashes parameters, dependency fingerprints, and module source for processing steps. Stored in manifest under `steps` (pipeline.py:11). A step is skipped when fingerprint and outputs unchanged; download steps exclude code so edits never trigger re-downloads (pipeline.py:8-11).
- API: `pipeline.build(stage_id, targets=None, force=False, on_event=callback)`, `pipeline.status(stage_id)` (pipeline.py:1-2).
- Steps ordered: terrain, roads, route, reach, side_candidates, canopy, junctions, corridor, pointcloud, surface, vista, imagery, centreline, package, stage_ir (architecture.md:175-193).

### Cache
- `core/copc.py`: per-chunk disk cache under `cache/` (one file per chunk, keyed by SHA1 of url+range+params, copc.py:67-68).
- `core/raster.py`: `_CACHE` of up to 400 `Raster` objects keyed by (resolved path, mtime) (raster.py:50-63).
- Stage build outputs go to `<stage>/build/` (per-kind subdirs via `area.kind_dir()`, core/area.py:36-39).
- Preprocessing data root: `PNOA_DATA_ROOT` in `scripts/agents/runner.env`, derived data goes to `processed/` under it (AGENTS.md rule 3). This path is not yet configured (runner.env is gitignored, example at runner.env.example:5).

---

## 9. Existing Copernicus / DEM fallback terrain source

File: `src/acr_map_generator/sources/terrain/copernicus_dem.py` (95 lines)

- Class `CopernicusDem`, id `copernicus_dem30`, kind `terrain` (lines 49-61).
- Coverage: worldwide (land). `covers()` returns `True` (line 67). No envelope → sorted after national providers by `providers()`.
- Source: Copernicus DEM GLO-30 (30 m), 1°×1° Cloud Optimized GeoTIFFs from AWS bucket `copernicus-dem-30m` (lines 3-4, 27). Heights above EGM2008 geoid (line 4). Surface model (DSM): tree tops in forests, not ground (lines 7-8).
- `fetch_bbox(bbox, res, out, crs, quiet)` (lines 80-92): reprojects bbox corners to WGS84, finds tiles via `tiles_over()`, fetches each with HEAD existence check, calls `warp.write_grid(urls, bbox, res, crs, out)`.
- Licence: Copernicus WorldDEM-30 (free; attribution + disclaimer required) (lines 9-12, 28-31).
- This is the fallback terrain source "elsewhere" when no national provider serves. For Spain (Córdoba), no national terrain provider exists yet (ICGC covers only Catalonia region ES-CT, `sources/terrain/icgc_met.py:41-53`), so Copernicus DEM would be selected for Córdoba by default — at 30 m and as a surface model, which is inadequate for a rally stage.

### ICGC (Spain/Catalonia) terrain provider: `src/acr_map_generator/sources/terrain/icgc_met.py` (71 lines)
- id `icgc_met`, country `ES`, region `ES-CT`, envelope Catalonia `(0.15, 40.5, 3.35, 42.9)` (lines 50-53). Coverage is Catalonia only, **not** Córdoba. Not applicable to the pilot.

---

## 10. Existing tests and test runner

### Test directory layout
`tests/` contains ~33 test files plus `conftest.py` and `tests/agents/`. There is **no `tests/pnoa/` directory** (glob confirmed: no files found). `tests/agents/test_team_policy.py` EXISTS.

`conftest.py` (41 lines): autouse fixture sets `ACRMG_HOME`, removes `ACRXS_WORK`, monkeypatches `PROJECTS_DIR` to `tmp_path`; `example_location` fixture copies the `examples/la_fauge` stage into a temp project. All tests work in isolated temp dirs, never in the user's projects.

### Existing test files relevant to providers
- `tests/test_registry.py` (31 lines): provider coverage/CRS/country selection, `native_crs`, `country_at`, `module_file`. No network.
- `tests/test_copernicus_dem.py` (34 lines): tile names, national-terrain-before-Copernicus selection, `drop_other_source`. Does `requests.head` to AWS (network) at copernicus_dem.py:76 — the test itself only calls `tile_name`/`tiles_over` (no network in test body).
- Other tests: test_aerials, test_builds, test_codriver, test_crs, test_draw, test_estonia_maaruum, test_fetch, test_geometry, test_ground_bake, test_gui_files, test_icgc_met, test_install, test_junctions, test_overlay, test_overpass, test_pacenotes, test_places, test_project, test_road_edges, test_road_evidence, test_route_import, test_route_store, test_satellite, test_sentinel2, test_session, test_speech, test_stage, test_surface, test_trace, test_tts, test_wales_lidar, test_warp.

### Test markers
No `pytest.mark.integration` or `pytest.mark.slow` found anywhere in `tests/` (grep returned no matches). The `unit` subcommand's `-m "not integration and not slow"` filter therefore matches all tests; `unit` and `pnoa` would run the same set if `tests/pnoa` existed.

### Test runner: `scripts/agents/run_tests.sh` (38 lines)
Already covered in section 1. Uses `flock`, timeout, Linux venvs outside `/mnt`. `full` runs `pytest -q` over the whole repository (qa-lead, /verify-loop only per the script header).

---

## 11. Data paths / .gitignore

File: `.gitignore` (45 lines)

Relevant entries:
- `data/` (line 13): "Downloaded / generated geodata (the cache)" — the data root/cache is gitignored.
- `out/` (line 15): "Results: the Stage IRs (out/<location>/stage_ir/<IR id>/), made by the build".
- `locations/*` (line 31) with exceptions `!locations/_template.toml`, `!locations/LICENSE`, `!locations/README.md` (lines 32-34): user's own stage files are not versioned; shared stages go in `examples/`.
- `.pytest_cache/`, `.ruff_cache/` (lines 37-38).
- `tools/**/bin/`, `tools/**/obj/` (lines 41-42): .NET build output.
- `scripts/agents/runner.env` (line 43): machine-specific env (gitignored).
- `tools/pnoa_preprocessor/config.local.yaml` (line 44): local preprocessing config (gitignored).
- `**/__oc_probe__*` (line 45).

AGENTS.md rule 3: "Original LAZ files are immutable. Derived data goes to the data root's `processed/` through `scripts/agents/run_pnoa.sh`, with checksums and provenance." The `processed/` subpath under `PNOA_DATA_ROOT` is not yet created; `run_pnoa.sh` expects `PNOA_DATA_ROOT` set in runner.env.

---

## 12. Stage pipeline commands (fetch, build) and Windows

### ACR pipeline (`run_acr.sh pipeline`)
`scripts/agents/run_acr.sh:21-26`: runs `$ACR_PIPELINE_CMD` (not yet configured — BLOCKED, line 22). The Python pipeline entry point is `pipeline.py` (`build()`/`status()`). The human must set `ACR_PIPELINE_CMD` after /recon (runner.env.example:18).

### Stage build (`run_acr.sh build`)
`scripts/agents/run_acr.sh:28-31`: runs `$ACR_BUILD_CMD` (not yet configured — BLOCKED, line 28). The builder (`builder/`) is .NET / PowerShell, Windows-native, ACR Extra Stages fork (architecture.md:9, builder/README.md). From WSL it would be called via interop (e.g. `powershell.exe -NoProfile -File ...`, runner.env.example:17). **Windows is required for the .NET builder stage build; the Python generator runs on Linux.**

### Preprocessing (`run_pnoa.sh`)
`scripts/agents/run_pnoa.sh` (37 lines): subcommands `inspect manifest preprocess dtm dsm canopy intensity index validate compare fixtures`. Maps to `python -m pnoa_preprocessor.cli <subcommand>` in the isolated `PNOA_VENV` (`PNOA_RUN="uv run --frozen --project tools/pnoa_preprocessor"`, runner.env.example:12). **The `tools/pnoa_preprocessor/` package and its `cli.py` do not yet exist** (glob confirmed no files), so `run_pnoa.sh` cannot run any subcommand except `--probe` until the human/preprocess-lead creates it. `run_pnoa.sh:23` rejects `PNOA_DATA_ROOT` on a Windows drive (/mnt/*).

---

## 13. Mismatches with the spec's assumptions

| # | Spec assumption (SPEC section) | Real repository | Mismatch / note |
|---|---|---|---|
| 1 | Spain/PNOA LiDAR terrain provider exists | No Spain/PNOA terrain provider. Only ICGC MET (Catalonia region ES-CT, `sources/terrain/icgc_met.py:41-53`) and Copernicus DEM 30 m worldwide fallback (`sources/terrain/copernicus_dem.py:49-61`). | **MISSING** — a Córdoba PNOA terrain provider must be created (`sources/terrain/cordoba_pnoa.py`, owned by provider-specialist per agent-roster.md:57). |
| 2 | Spain/PNOA point-cloud provider exists | No Spain/PNOA point-cloud provider. Only IGN LiDAR HD COPC (France, `sources/pointcloud/ign_lidarhd_copc.py`) and Estonia MAARUM (`sources/pointcloud/estonia_maaruum.py`). | **MISSING** — must be created (`sources/pointcloud/cordoba_pnoa.py`, agent-roster.md:59). |
| 3 | Spain/PNOA canopy provider may exist | No Spain/PNOA canopy provider. Only France (IGN MNH), Estonia, Wales. | **MISSING / decision** — canopy only if required (SPEC 19 Phase 3). |
| 4 | `tests/pnoa/` and fixtures exist | **Does not exist** (glob: no files found). `run_pnoa.sh` references `tests/pnoa/fixtures/make_fixtures.py` (line 28) and `run_tests.sh unit/pnoa` target `tests/pnoa` (lines 23-24). | **MISSING** — to be created by test-specialist (agent-roster.md:61). |
| 5 | `tools/pnoa_preprocessor/` package exists | **Does not exist** (glob: no files found). `run_pnoa.sh` invokes `python -m pnoa_preprocessor.cli` (line 35). | **MISSING** — to be created by preprocess-lead (agent-roster.md:38-63). |
| 6 | `run_acr.sh` commands configured | `ACR_PIPELINE_CMD=""` and `ACR_BUILD_CMD=""` (runner.env.example:18-19); `run_acr.sh` exits 3 with BLOCKED (lines 22, 28). | **BLOCKED** — human must fill `runner.env` after /recon. |
| 7 | PNOA-MA imagery for Spain | EXISTS as imagery/web-tile provider (`sources/imagery/aerials.py:64-70`, `es_pnoa`, 25 cm, CC BY 4.0). | EXISTS — reusable for imagery/ground bake, not for terrain/point cloud. |
| 8 | CNIG/PNOA LiDAR download availability | Not verified in repo. `docs/data-sources.md` mentions CNIG (PNOA LiDAR) for Catalunya alongside ICGC (line 30) but no implementation. | **UNCONFIRMED** — CNIG PNOA LiDAR availability/licence for Córdoba must be checked by lidar-data-specialist. |
| 9 | Vertical reference status | `crs.NATIONAL_CRS` has `ES: ETRS89_UTM` (crs.py:26) — ETRS89 / UTM 29N-31N for mainland Spain. Vertical datum (EGN08/ETRS89 height) not addressed in code. | **UNCONFIRMED** — geodesy-specialist must verify vertical reference for PNOA LiDAR in Córdoba (AGENTS.md rule 4). |
| 10 | `tests/agents/` exists | EXISTS (`tests/agents/test_team_policy.py`). | EXISTS. |
| 11 | Integration/slow pytest markers | None found in `tests/`. | The `unit` filter `-m "not integration and not slow"` matches everything; `unit` and `pnoa` are equivalent until markers are added. |

---

## 14. Cheap full test run? verdict (for qa-lead, T-01)

**Not confirmed cheap.** I was instructed not to run `bash scripts/agents/run_tests.sh full` myself (that is qa-lead's T-01, /verify-loop only). Rough evidence from the repo:

- Test files in `tests/`: 33 `.py` files + `conftest.py` + `tests/agents/test_team_policy.py`. Approx. 35 test modules.
- No `integration` or `slow` markers exist anywhere, so the `full` suite runs everything including potentially network-dependent tests (e.g. `test_copernicus_dem.py` calls into `copernicus_dem.py` which does `requests.head` to AWS at line 76; `test_fetch`, `test_sentinel2`, `test_aerials` may hit network).
- `TEST_TIMEOUT=1800` (runner.env.example:22) — a 30-minute budget suggests the full suite is not expected to be instantaneous.
- `tests/pnoa/` does not exist yet, so the pnoa-specific portion of `full` is currently empty.
- `conftest.py` isolates every test in `tmp_path` and sets `ACRMG_HOME`, so tests are hermetic and fast individually; total wall time depends on count and any network calls.

**Verdict:** `full` is plausibly a few minutes but not "cheap" in the sense of safe to run casually — it may include network-dependent tests and has a 30-minute timeout ceiling. `qa-lead` should baseline it with `collect` first (T-01), then decide whether `full` can run in CI. Do not run it now.

---

## 15. Proposed path list for policy variables

The following paths are referenced by SPEC/AGENTS but do not exist yet. Values to be filled by the human into `agents/policy/agent_policy.json` (data root, etc.) and then reflected in code:

| Variable / path | Proposed value | Owner (per agent-roster.md) | Status |
|---|---|---|---|
| `PNOA_DATA_ROOT` | `$HOME/data/cordoba_pnoa` (runner.env.example:5) | integration-lead (.gitignore:44) | Not configured (runner.env gitignored) |
| Preprocessing package | `tools/pnoa_preprocessor/` | preprocess-lead (roster:38-43) | **MISSING** |
| `scripts/pnoa/*.py` | `scripts/pnoa/` (README, config.example.yaml, inspect_laz.py, ...) | preprocess-lead (roster:43) | Not created |
| `tests/pnoa/**` | `tests/pnoa/` (fixtures, test_*.py) | test-specialist (roster:61) | **MISSING** |
| Local terrain provider | `src/acr_map_generator/sources/terrain/cordoba_pnoa.py` | provider-specialist (roster:57) | **MISSING** |
| Local canopy provider | `src/acr_map_generator/sources/canopy/cordoba_pnoa.py` | provider-specialist (roster:58) | **MISSING** (only if required) |
| Local point-cloud provider | `src/acr_map_generator/sources/pointcloud/cordoba_pnoa.py` | provider-specialist (roster:59) | **MISSING** |
| `ACR_PIPELINE_CMD` | To be set by human in runner.env | pnoa-director | Empty (run_acr.sh:22) |
| `ACR_BUILD_CMD` | To be set by human in runner.env (Windows builder) | pnoa-director | Empty (run_acr.sh:28) |
| Derived data output | `<PNOA_DATA_ROOT>/processed/` | preprocess-lead / laz-specialist | Not created (AGENTS.md rule 3) |

Registration convention to follow for the three new providers: module under `sources/<kind>/cordoba_pnoa.py`, `register(...)` at module level, imported in `sources/<kind>/__init__.py`. Import order in `__init__.py` determines tie-break among providers with equal envelope status (`providers()` sorts envelope-first, then import order).

---

## 16. Open questions for the human

1. **Route choice (Phase 1):** Which 5–10 km pilot route in Córdoba province? Needed to define the WGS84 bbox, tile set, and working CRS (likely ETRS89 / UTM 30N, EPSG:25830, per `crs.NATIONAL_CRS["ES"] = ETRS89_UTM` → `EPSG:25800 + zone`, crs.py:70-71).

2. **CNIG / PNOA LiDAR:** Does CNIG (PNOA LiDAR) serve Córdoba province? What tile IDs, CRS (ETRS89 / UTM 30N?), vertical datum (EGN08?), point density, classification scheme, licence, and download URL pattern? `docs/data-sources.md:30` mentions CNIG PNOA LiDAR for Catalunya only; Córdoba coverage and terms are UNCONFIRMED. Owner: lidar-data-specialist.

3. **Vertical reference:** Only geodesy-specialist can mark vertical reference `verified` with a cited source (AGENTS.md rule 4). PNOA LiDAR vertical datum for Córdoba is UNCONFIRMED.

4. **Windows stage build:** `ACR_BUILD_CMD` is empty; the .NET builder is Windows-native. Who runs the Windows build, and via what interop (pwsh.exe from WSL, or a separate Windows machine)? Needed before Phase 4 end-to-end.

5. **Canopy requirement:** Is a canopy provider required for the Córdoba pilot, or can canopy be skipped (Agricultural/open terrain)? SPEC 19 Phase 3 says "only if required by the existing ACR workflow."

6. **`runner.env`:** The human must copy `runner.env.example` to `runner.env`, set `PNOA_DATA_ROOT` (outside /mnt), `ACR_VENV`, `PNOA_VENV`, and fill `ACR_PIPELINE_CMD`/`ACR_BUILD_CMD` after /recon. Who does this and when?

7. **`tests/pnoa` and `tools/pnoa_preprocessor`:** These are referenced by `run_tests.sh` and `run_pnoa.sh` but do not exist. Who creates them (test-specialist / preprocess-lead) and on what timeline?

8. **PNOA-MA imagery reuse:** The `es_pnoa` provider (25 cm, CC BY 4.0) EXISTS for imagery. Confirm it suffices for Córdoba ground bake/map background, or whether a separate imagery adapter is needed (SPEC 10.6).

---

## 17. Summary: EXISTS / MISSING per spec path

All 8 spec-guessed paths from SPEC section 6 EXIST:

1. `src/acr_map_generator/sources/terrain/` — EXISTS
2. `src/acr_map_generator/sources/canopy/` — EXISTS
3. `src/acr_map_generator/sources/pointcloud/` — EXISTS
4. `src/acr_map_generator/core/registry.py` — EXISTS (provider contract: GridProvider, PointCloudProvider, ImageryProvider; register/select)
5. `src/acr_map_generator/core/laz.py` — EXISTS (whole-file LAZ/LAS reader, formats 0-10)
6. `src/acr_map_generator/process/corridor.py` — EXISTS (0.5 m DTM corridor tiles)
7. `src/acr_map_generator/process/pointcloud.py` — EXISTS (ground-return intensity sampling)
8. `src/acr_map_generator/process/canopy.py` — EXISTS (canopy height tiles)

Missing spec-referenced items (not in the section-6 list but assumed by SPEC):
- Spain/PNOA terrain provider: **MISSING** (`sources/terrain/cordoba_pnoa.py`)
- Spain/PNOA point-cloud provider: **MISSING** (`sources/pointcloud/cordoba_pnoa.py`)
- Spain/PNOA canopy provider: **MISSING** (`sources/canopy/cordoba_pnoa.py`, only if required)
- `tests/pnoa/`: **MISSING**
- `tools/pnoa_preprocessor/`: **MISSING** (referenced by run_pnoa.sh)
- `ACR_PIPELINE_CMD` / `ACR_BUILD_CMD`: **EMPTY / BLOCKED** (run_acr.sh)

Existing and reusable for Córdoba:
- PNOA-MA imagery provider (`sources/imagery/aerials.py:64-70`, `es_pnoa`, 25 cm, CC BY 4.0)
- Copernicus DEM 30 m fallback (`sources/terrain/copernicus_dem.py`) — inadequate resolution/surface model for a rally stage
- ICGC MET terrain — Catalonia only, not Córdoba

Blocking mismatches: no Spain/PNOA terrain or point-cloud provider; preprocessing package and pnoa tests not yet created; `run_acr.sh` commands unconfigured; CNIG PNOA LiDAR availability and vertical datum for Córdoba UNCONFIRMED.

---

End of recon-notes.md. Owner: repo-scout (docs/pnoa/recon/**). No code changes made; write only this file.
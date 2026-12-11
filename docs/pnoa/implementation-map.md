# Implementation map — PNOA Córdoba (Phase 0, T-02)

Owner: spec-keeper (sole writer of this file). Evidence: docs/pnoa/recon/recon-notes.md (T-00), docs/pnoa/verify/baseline.md (T-01), agents/policy/agent_policy.json variables block (lines 18-25), docs/pnoa/SPEC.md sections 6-9 and 19. No values are invented; unknown = UNCONFIRMED.

## Map: spec phases 1-4 -> exact files to ADD vs CHANGE

### Phase 1 — Small data sample (SPEC 19:775-780)

No ACRMapGenerator code changes. Data acquisition and verification are specialist research (docs/pnoa/research/**).

| File | ADD / CHANGE | Owner | Evidence |
|---|---|---|---|
| docs/pnoa/research/sources/** | ADD (complete) | lidar-data-specialist | PNOA LiDAR 3rd coverage, Andalucia 2024, NPC02: tile IDs PNOA_2024_AND_{322,323,324}-{4228,4229,4230}_H30_NPC02.LAZ confirmed (9 tiles, 79,643,751 points, EPSG:25830 from headers, class 2 present, density 6.81-10.13 pts/m2) — docs/pnoa/research/sources/inspection.md. CNIG/PNOA product page: https://pnoa.ign.es/pnoa-lidar/productos-a-descarga (docs/pnoa/research/geodesy/adr.md). docs/data-sources.md:30 covers Catalunya only. Licence and acquisition date UNCONFIRMED (not reported by the inspector). |
| docs/pnoa/research/geodesy/** | ADD (complete) | geodesy-specialist | Horizontal EPSG:25830 header-confirmed on all 9 tiles; vertical orthometric EGM2008-REDNAP verified by IGN/CNIG NPC02 classification spec v260320 section 1.c-1.d; no vertical CRS in-file; benchmark QA pending SPEC 15 — docs/pnoa/research/geodesy/adr.md (T-09). |
| docs/pnoa/data-acquisition.md | ADD | lidar-data-specialist | Manual download procedure if the CNIG catalogue needs interactive tile selection or terms acceptance (SPEC 9.2); the 9 tiles were delivered by the human and frozen with SHA256SUMS (sprint-current.md Phase 1 data). |

Ordering (D-0028, human approval 2026-12-08): the Phase 2 package skeleton, inspect.py and tests/pnoa/** are pulled forward ahead of the Phase 1 raw-tile inspection (`run_pnoa.sh inspect`) and the Phase 1 gate; the full Phase 2 preprocessor (DTM/DSM/CHM/intensity/manifest) still follows the gate.

UNCONFIRMED in Phase 1: acquisition date (not reported by the inspector; filename year 2024 not confirmed from header/WKT) and licence. Confirmed for the pilot: route (4.82 km espiel_ss4, EPSG:25830 working CRS — D-0026/D-0035), CNIG tile IDs (D-0031), CRS EPSG:25830 (D-0032), vertical datum orthometric EGM2008-REDNAP (D-0032).

### Phase 2 — Preprocessor (SPEC 19:782-789; SPEC sections 7-9)

Separate package; preprocessing dependencies stay out of the ACR core runtime (SPEC 7-8; pyproject.toml :17-28 lists no PDAL/GDAL).

ADD:
- tools/pnoa_preprocessor/pyproject.toml — isolated project; run_pnoa.sh runs `uv run --frozen --project tools/pnoa_preprocessor` then `python -m pnoa_preprocessor.cli` (recon-notes.md :316-317). Package MISSING today (recon-notes.md :329).
- tools/pnoa_preprocessor/config.example.yaml
- tools/pnoa_preprocessor/src/pnoa_preprocessor/__init__.py, config.py, cli.py — preprocess-lead owns (agent_policy.json :349-351)
- tools/pnoa_preprocessor/src/pnoa_preprocessor/inspect.py, manifest.py, download.py, preprocess.py, tile_index.py — laz-specialist owns (:458-462)
- tools/pnoa_preprocessor/src/pnoa_preprocessor/raster_io.py, dtm.py, dsm.py, canopy.py, intensity.py — raster-specialist owns (:490-494)
- tools/pnoa_preprocessor/src/pnoa_preprocessor/validate.py, compare.py — validation-specialist owns (:565-566)
- scripts/pnoa/*.py — thin CLIs: inspect_laz.py, download_manifest.py, preprocess_lidar.py, generate_dtm.py, generate_dsm.py, generate_canopy.py, generate_intensity.py, build_tile_index.py, validate_dataset.py (SPEC 7:277-287; recon-notes.md :360)
- tests/pnoa/** — synthetic LAS/LAZ/GeoTIFF fixtures plus test_*.py (test-specialist; tests/pnoa MISSING, recon-notes.md :411, baseline.md :76)

CHANGE: none in src/acr_map_generator. .gitignore already covers tools/pnoa_preprocessor/config.local.yaml (:44) and scripts/agents/runner.env (:43); no change required.

Interfaces: n/a — separate package (run_pnoa.sh :35), keeping preprocessing-only dependencies out of the core runtime.

### Phase 3 — Local ACR adapters (SPEC 19:790-797)

ADD:
- src/acr_map_generator/sources/terrain/cordoba_pnoa.py — terrain provider
- src/acr_map_generator/sources/pointcloud/cordoba_pnoa.py — point-cloud provider
- src/acr_map_generator/sources/canopy/cordoba_pnoa.py — canopy provider, ONLY if required (UNCONFIRMED, recon Q5; SPEC 19 Phase 3)

CHANGE:
- src/acr_map_generator/sources/terrain/__init__.py — add import so the module self-registers
- src/acr_map_generator/sources/pointcloud/__init__.py — add import
- src/acr_map_generator/sources/canopy/__init__.py — add import (only if the canopy provider is added)

No change to src/acr_map_generator/core/registry.py: KINDS already includes terrain, canopy and pointcloud (registry.py :26) and register()/select() already exist (registry.py :179-226). Provider id cordoba_pnoa per kind follows the file-name convention but is UNCONFIRMED until the register() calls exist in code. Existing and reusable, unchanged: PNOA-MA imagery es_pnoa (sources/imagery/aerials.py :64-70, 25 cm, CC BY 4.0) for imagery/ground bake; Copernicus DEM 30 m fallback is inadequate for a rally stage (recon-notes.md :263); ICGC MET is Catalonia only (sources/terrain/icgc_met.py :41-53).

### Phase 4 — End-to-end pilot (SPEC 19:799-804)

ADD: none (no code).
CHANGE: scripts/agents/runner.env (human-only, gitignored at .gitignore :43) — set PNOA_DATA_ROOT outside /mnt (run_pnoa.sh :23 rejects /mnt), ACR_PIPELINE_CMD and ACR_BUILD_CMD (both empty → run_acr.sh blocked at :22-28). Windows .NET stage build UNCONFIRMED (recon Q4). ACR pipeline.build()/status() (pipeline.py :1-2) and Stage IR v2 (export/stage_ir.py) are consumed unchanged per the AGENTS.md mission.

## Existing interfaces each new module satisfies

| New module | Interface satisfied | Defined at | Consumer |
|---|---|---|---|
| sources/terrain/cordoba_pnoa.py | GridProvider: fetch_bbox(bbox, res, out, crs) -> float32 GeoTIFF | core/registry.py :142-150 | process/corridor.py fetch_corridor: registry.select("terrain", area) :61, fetch_bbox :62-63, writes <area>/terrain_fine/ :94-100 |
| sources/pointcloud/cordoba_pnoa.py | PointCloudProvider: tiles(bbox, cache) + read_near(tile_url, pts, band, cache) -> (Points, dict) | core/registry.py :153-163 | process/pointcloud.py fetch_pointcloud: registry.select("pointcloud", area) :74, tiles :91, read_near :93, ground filter classification == 2 and last_return :99, intensity tiles :115-145 |
| sources/canopy/cordoba_pnoa.py | GridProvider (same contract as terrain) | core/registry.py :142-150 | process/canopy.py fetch_canopy :45-85 (RES=1.0 m, TILE=256 m, BUFFER=25 m at :16-19) — only if required |
| All three cordoba_pnoa modules | Provider registration via register(...); SourceInfo fields (id, kind, crs, envelope, attribution, licence, ...) | register: core/registry.py :179-184; SourceInfo: :74-122; KINDS: :26 | Imported in sources/<kind>/__init__.py at module load; _load() imports all sources/__init__ modules (registry.py :187-195) |
| Point-cloud module | Points (x, y, z, intensity, classification, last_return) plus LAZ reader reuse | core/copc.py :49-57 (structure shared with core/laz.py); core/laz.py read(path) -> Points :35-83, LAS formats 0-10 | Reuse guidance SPEC 10.3 / recon-notes.md :185 |

### ACRMapGenerator v0.7.0 impact (merge 712fbcc) — provider contracts

Source: docs/pnoa/recon/v0.7.0-impact.md (T-18 recon, read-only; no code edited). All code refs are src/acr_map_generator/ unless noted.

- No GridProvider or PointCloudProvider signature change: GridProvider.fetch_bbox (registry.py:149-151) and PointCloudProvider.tiles/read_near (registry.py:160-165) are byte-identical pre/post merge; the three existing point-cloud providers keep the same signatures (icgc_lidar.py:70,82; ign_lidarhd_copc.py:50,75; estonia_maaruum.py:85,105). Our cordoba_pnoa provider signatures stay tiles(bbox, cache) + read_near(tile_url, pts, band, cache).
- KINDS gains "landcover" (registry.py:26): an optional landcover kind exists; scenery falls back to shape-based kinds without a landcover provider (v0.7.0-impact.md §5), so sources/landcover/cordoba_pnoa.py is optional.
- SourceInfo gains optional classes: tuple[int, ...] = () (registry.py:94-97); SourceInfo.density optional, 0 = unknown taken as dense (v0.7.0-impact.md §4).
- New scenery step (process/scenery.py, registered pipeline.py:439-458): optional, runs after centreline+junctions when [scenery] is enabled and a point-cloud provider covers the area. It reads provider.read_near and needs Points x,y,z,classification: ground 2/8, low vegetation 3, trees 4/5 (TREE_CLASSES), buildings 6 (BUILDING_CLASS); noise 7/18 filtered (NOISE_CLASSES); density >= 4.0 pts/m2 (MIN_DENSITY = 4.0, scenery.py:36, 72-74; data_support :70-78).
- Pre-existing pointcloud/intensity step needs x,y,intensity, classification==2 (ground), last_return (pointcloud.py:109-115). z is needed by scenery only. Full Points (x,y,z,intensity,classification,last_return, core/copc.py:50-57) satisfies both steps.
- core/laz.read(path)->Points signature unchanged (laz.py:39); adds parallel selective decompression for formats 6-10, near() (laz.py:113-144) and resumable download() (laz.py:147-172). fetch_pointcloud(stage)->Path unchanged (pointcloud.py:81).
- Consequence for sources/pointcloud/cordoba_pnoa.py (Phase 3): must return full Points and declare SourceInfo.classes (e.g. (2,3,4,5,6)) and density (v0.7.0-impact.md §5). Whether PNOA LiDAR actually carries classes 3-6 is UNCONFIRMED (v0.7.0-impact.md §6); SourceInfo.classes = () until stated and data_support checks the points at build (scenery.py:76-79).

## Counts

- ADD: tools/pnoa_preprocessor/ package (~15 modules + pyproject.toml + config.example.yaml per the role ownerships in agent_policy.json :349-583), scripts/pnoa/ thin CLIs (8 per SPEC 7:277-287), tests/pnoa/** (fixtures + tests, count tbd by test-specialist), 3 provider modules.
- CHANGE: 3 files — sources/terrain/__init__.py, sources/pointcloud/__init__.py, sources/canopy/__init__.py (imports only). Plus the human-only scripts/agents/runner.env.

## UNCONFIRMED — human must decide at the Phase 0 gate

- Pilot route: which 5-10 km rally route in Córdoba province (defines the WGS84 bbox, tile set and working CRS) — recon Q1
- CNIG PNOA LiDAR: does it serve Córdoba? Tile IDs, CRS, vertical datum, density, classification, licence, download URL — recon Q2; docs/data-sources.md:30 covers Catalunya only
- CRS/vertical datum for Córdoba PNOA LiDAR: horizontal likely ETRS89/UTM 30N (crs.py :26, ES: ETRS89_UTM) UNCONFIRMED; vertical UNCONFIRMED — only geodesy-specialist may mark verified with a cited source (AGENTS.md rule 4)
- Canopy provider required for the Córdoba pilot? — recon Q5
- Windows stage build: who runs the .NET builder and via which interop (pwsh.exe from WSL or a separate Windows machine)? — recon Q4; ACR_BUILD_CMD empty, run_acr.sh :28-31 blocked
- Provider ids (cordoba_pnoa per kind): not yet present in code
- runner.env contents: PNOA_DATA_ROOT must be outside /mnt (run_pnoa.sh :23); human must copy runner.env.example and fill it (recon Q6)

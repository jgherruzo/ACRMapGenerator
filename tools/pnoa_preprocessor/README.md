# pnoa_preprocessor

Offline preprocessing of PNOA LiDAR and terrain for ACRMapGenerator. It is a separate uv
project in this folder (`pyproject.toml`, `uv.lock`), isolated from ACRMapGenerator's
runtime dependencies (D-0016); it depends on the repository's `acr-map-generator` package
as an editable path source (`[tool.uv.sources]`).

## Run

From the repository root:

```bash
uv run --frozen --project tools/pnoa_preprocessor python -m pnoa_preprocessor.cli --help
uv run --frozen --project tools/pnoa_preprocessor python -m pnoa_preprocessor.cli inspect --root "$PNOA_DATA_ROOT"
```

In an agent session use the human-owned wrapper instead, which reads the data root and
config from `scripts/agents/runner.env` and tees the output to a log:

```bash
bash scripts/agents/run_pnoa.sh <subcommand> [args]
```

`run_pnoa.sh` maps to `python -m pnoa_preprocessor.cli <sub> --root "$PNOA_DATA_ROOT"
--config "$PNOA_CONFIG"` and writes `$PNOA_DATA_ROOT/logs/<UTC timestamp>-<sub>.log`. It
refuses a data root under `/mnt` (keep LiDAR data in the Linux filesystem).

Verified example, recorded in `docs/pnoa/research/sources/inspection.md`:

```bash
bash scripts/agents/run_pnoa.sh inspect --route pilot/espiel_ss4.route.geojson
# exit 0; log /home/pepe_/data/cordoba_pnoa/logs/20261209T225639Z-inspect.log
```

## Configuration

`--config` is optional: without it (or when the file is missing) the built-in defaults in
`src/pnoa_preprocessor/config.py` are used and a warning is printed. The keys follow SPEC
11: `dataset` (name, root, horizontal CRS, vertical reference status, source product),
`processing`, `pilot` (route file, corridor and tile buffers) and `validation`.

`config.example.yaml` documents the defaults; copy it to `config.local.yaml` for a real
run (the runner's `PNOA_CONFIG` default). `--root` on the command line wins over
`dataset.root`.

The data root must be outside the Git repository. The usual layout is
`scripts/agents/setup_data_root.sh`'s: `raw/{laz,elevation,orthophoto}/`,
`processed/{pointcloud,terrain,intensity,metadata}/`, `logs/`.

## Subcommands

| Subcommand | Status | What it does |
|---|---|---|
| `inspect` | implemented | Per-tile JSON report of the raw LAZ/LAS (header CRS, bounds, point counts, class histogram, density). `--route GEOJSON` adds route coverage against the route plus `--tile-buffer-m` (default 100, from `pilot.tile_buffer_m`); `--route-crs` defaults to `EPSG:4326`. Inputs default to `<root>/raw/laz/*.laz|*.las`. |
| `index` | implemented | Deterministic tile index JSON (tile id, relative path, bounds, source CRS, point count, class histogram, checksum reference, vertical-reference status). `--out PATH` also writes it; `--checksums FILE` references a `SHA256SUMS`; `--header-only` skips the class histogram. To feed the ACR point-cloud provider, write it to `<root>/processed/metadata/tile_index.json`. |
| `dtm` | implemented | DTM from class-2 ground points, windowed with an edge margin. Resolution 0.5 m only when every tile has >= 4 ground points/m², else the 1.0 m fallback (never upsampled); `--compare-methods` compares linear and IDW on a held-out sample and records the recommendation. Writes `<root>/processed/terrain/dtm.tif` (or `--out`) plus its `.json` sidecar (provenance, vertical reference, resolution decision). |
| `manifest` | implemented | Provenance manifest: raw inputs as SHA-256 references, derived outputs with their SHA-256, CRS aggregate, vertical-reference status, DTM resolution and its reason, software versions and config fingerprint. Writes `<root>/processed/metadata/manifest.json` (or `--out`). |
| `validate` | implemented | Validation report (PASS/WARN/FAIL per check) over the manifest, tile index, DTM, checksums and processed rasters; writes `processed/metadata/validation_report.json` and a `.md` summary. An unverified vertical reference blocks production: hard failure with `--require-known-vertical true` (the `validation.require_known_vertical_reference` default), warning otherwise. Exit 2 on hard failures. |
| `compare` | implemented | DTM versus a reference raster (e.g. Copernicus or an official MDT) at sampled points, optionally restricted to the route corridor; writes `processed/metadata/comparison_report.json`. Reads `--dtm` (default `processed/terrain/dtm.tif`) and needs `--reference`. |
| `preprocess`, `dsm`, `canopy`, `intensity` | not implemented | Print an explicit "not implemented yet" message and exit 2, never a fake success. |

Every implemented subcommand accepts `-h`/`--help` for its own usage; the CLI as a whole
prints its usage with `--help`.

## Outputs

| Path (under the data root unless `--out` is given) | Written by |
|---|---|
| `processed/terrain/dtm.tif` + `dtm.tif.json` | `dtm` |
| `processed/metadata/tile_index.json` (with `index --out ...`) | `index` |
| `processed/metadata/manifest.json` | `manifest` |
| `processed/metadata/validation_report.json` / `.md` | `validate` |
| `processed/metadata/comparison_report.json` | `compare` |
| `logs/<timestamp>-<sub>.log` | `run_pnoa.sh` |

The ACR providers read `processed/terrain/*.tif` with `dtm` in the stem and the tile index;
see `docs/pnoa/guide/acr-integration.md`.

## Licence and attribution

The repository is MIT OR Apache-2.0. The PNOA data it processes is not: PNOA LiDAR is
distributed by IGN/CNIG under Orden FOM/2807/2015, compatible with CC BY 4.0 (D-0036).
Attribution formula (CNIG, `docs/pnoa/research/sources/tiles.md` §2): "LiDAR-PNOA-cob3 -
2022-2025 © Organismo Autónomo Centro Nacional de Información Geográfica (CNIG), Calle
General Ibáñez de Ibero, 3, 28003 Madrid, NIF ES Q2817024I, NIPO 798-20-071-1, DOI
10.7419/162.09.2020." Raw LAZ files are never committed to the repository (D-0009).

## Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| `missing .../scripts/agents/runner.env (copy runner.env.example and fill it)` | No runner.env | Copy `runner.env.example` and fill it (human-owned) |
| `PNOA_DATA_ROOT is on a Windows drive; keep LiDAR data in the Linux filesystem` | Data root under `/mnt` | Move it to the Linux filesystem |
| `config ... not found; using built-in defaults` | No config file at `PNOA_CONFIG` | Create `config.local.yaml` or ignore if defaults are intended |
| `no data root (pass --root or set dataset.root)` | Neither given | Pass `--root` or set `dataset.root` |
| `subcommand '...' is not implemented yet` | Stub subcommand | Use an implemented one (table above) |
| `index` output not found by the ACR provider | Index printed to stdout only | Re-run with `--out <root>/processed/metadata/tile_index.json` |

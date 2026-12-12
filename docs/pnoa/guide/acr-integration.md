# ACR integration guide: Córdoba PNOA providers

How a Córdoba stage uses the local PNOA data prepared by the preprocessor: the data root,
the stage configuration and provider pinning.

## 1. What is integrated

Two local providers, both registered as `cordoba_pnoa`, one per data kind:

| Kind | Module | Reads | Contract |
|---|---|---|---|
| `terrain` | `src/acr_map_generator/sources/terrain/cordoba_pnoa.py` | DTM GeoTIFF under `processed/terrain/` | `GridProvider`: `fetch_bbox()` (and `fetch()`) |
| `pointcloud` | `src/acr_map_generator/sources/pointcloud/cordoba_pnoa.py` | Classified LAZ tiles + tile index | `PointCloudProvider`: `tiles()`, `read_near()` |

- No `cordoba_pnoa` canopy provider is registered: the scenery step uses the classified
  point cloud, not a canopy raster.
- The existing Spain imagery provider `es_pnoa` (PNOA-MA aerial, 25 cm) is separate and
  unchanged; it is not part of the local PNOA preprocessing.
- Both providers adapt prepared data to the existing provider contracts: no Stage IR or
  builder change is involved.

## 2. Data root (DATA_ROOT)

Both providers resolve the data root in this order:

1. the constructor argument `data_root=...` (Python API),
2. `PNOA_DATA_ROOT`,
3. `ACRMG_PNOA_DATA_ROOT` (older spelling),
4. `~/data/cordoba_pnoa`.

The team policy's DATA_ROOT is `~/data/cordoba_pnoa` (D-0027).

```bash
export PNOA_DATA_ROOT="$HOME/data/cordoba_pnoa"
```

Set it in the environment that starts ACRMapGenerator (or accept the default). The file
`scripts/agents/runner.env` is read by the agent runners only (`run_pnoa.sh`,
`run_acr.sh`, `run_tests.sh`), not by the app.

Layout the providers read:

```text
$PNOA_DATA_ROOT/
  raw/laz/              original PNOA LAZ tiles (immutable)
  processed/
    terrain/            DTM GeoTIFFs (*.tif with "dtm" in the stem)
    metadata/           tile_index.json, manifest.json, validation_report.json, ...
  logs/                 runner logs (written by run_pnoa.sh)
```

Keep the data root outside the Git repository. `run_pnoa.sh` additionally refuses a root
under `/mnt` (Windows drive) for preprocessing commands; the providers themselves only
read the path they are given.

## 3. What must exist under the data root

**Terrain.** `processed/terrain/` must hold at least one `*.tif` whose stem contains `dtm`
(e.g. `dtm.tif`, `dtm_050cm.tif`). The provider picks the finest native resolution; on a
tie, `dtm.tif` first. Its `covers()` is true only when:

- the stage area is inside the declared envelope `(-4.8, 38.15, -4.7, 38.22)` (WGS84),
  `west, south, east, north`, and its centre inside Spain's border,
- the stage working CRS is `EPSG:25830`,
- at least one DTM candidate exists.

It never upsamples: a request finer than the DTM's native resolution is an error.

**Point cloud.** A tile index at `processed/metadata/tile_index.json` (fallbacks:
`processed/tile_index.json`, `tile_index.json`) with at least one tile record, and the
tile files under `raw/laz/` (or at the path each record names). Records whose confirmed
source CRS is not `EPSG:25830` are skipped. Without an index the provider reports itself
unavailable: the step is skipped when the provider is auto-selected, and the build fails
when it is pinned.

## 4. Stage configuration example

The pilot stage file `pilot/espiel_ss4.toml` (Stage IR id `espiel_ss4`), with the Córdoba
pins added:

```toml
[terrain]
crs = "EPSG:25830"           # the only working CRS cordoba_pnoa serves
resolution = 1.0            # base DTM cell size (m)
margin = 1000               # m around the line for the fetch area

[terrain.sources]
terrain = "cordoba_pnoa"
pointcloud = "cordoba_pnoa"

[scenery]                   # optional: trees and buildings from the point cloud
enabled = true
```

The same pin inline:

```toml
[terrain]
sources = { terrain = "cordoba_pnoa", pointcloud = "cordoba_pnoa" }
```

Notes:

- `crs` must be `EPSG:25830`: it is the only working CRS `cordoba_pnoa` serves, and the
  provider reports itself unavailable for any other. The pilot stage sets it explicitly.
- `[terrain] sources` maps a data kind to a provider id for `terrain`, `roads`, `imagery`,
  `canopy`, `pointcloud` and `landcover`. Other keys are ignored, and ids are checked only
  when the build selects them.
- Pin `pointcloud` only if the point cloud and scenery steps should use the local tiles:
  with a pin, a missing tile index is a hard error instead of a skip.

## 5. Provider pinning

Selection order (`registry.select`):

1. explicit `provider_id` argument (Python API),
2. the stage file's `[terrain] sources` entry for that kind,
3. the first registered provider whose `covers(area)` is true (providers with an envelope
   first, then worldwide fallbacks).

Ways to pin:

- Stage file: `[terrain.sources]` as above.
- Python: `registry.select("terrain", area, provider_id="cordoba_pnoa")`.
- There is no CLI option to pin a provider in this version; `acr-map-generator sources
  [kind]` only lists them.

A pin is enforced, not a hint: when the pinned provider does not cover the area,
selection raises `ValueError: terrain provider 'cordoba_pnoa' does not cover area '...'`
and does not fall back to another provider.

## 6. Commands

```bash
# list registered providers of a kind (id, coverage, licence)
acr-map-generator sources terrain
acr-map-generator sources pointcloud

# check the stage file (schema, including [terrain] sources)
acr-map-generator validate <stage-id>

# build and inspect the per-step state
acr-map-generator build <stage-id>
acr-map-generator status <stage-id>
```

`<stage-id>` is `<location>_<stage>` (`core/stage.py`). In agent sessions the pipeline
runs only through `bash scripts/agents/run_acr.sh pipeline ...`.

## 7. What happens at build time

- `terrain`: `fetch()` covers the stage area at `[terrain] resolution`, warped onto the
  stage grid in `EPSG:25830` (float32 GeoTIFF).
- `corridor`: fetches 0.5 m tiles (256 m tiles, 60 m either side of the reach) around the
  line; this requires the DTM's native resolution to be 0.5 m or finer.
- `vista`: a 25 m coarse terrain over the centreline bbox plus 5 km, from the same DTM.
- `pointcloud`: reads the indexed tiles near the line and keeps the full points
  (x, y, z, intensity, classification, last return).
- `scenery` (only with `[scenery] enabled = true`): trees and buildings from the
  vegetation (3/4/5) and building (6) classes; the provider declares classes
  `(2, 3, 4, 5, 6)` and a density of 8.0 points/m².
- Every layer is recorded in the stage's `build/manifest.json` with the provider,
  licence and attribution.

## 8. Known limitations

- **Vertical reference.** DTM heights are kept as orthometric metres (EGM2008-REDNAP)
  with no geoid or ellipsoid transform. The vertical reference is verified from the
  governing product specification (D-0032); the independent benchmark consistency check
  is still pending (SPEC 15).
- **Declared envelope.** The provider's envelope is `(-4.8, 38.15, -4.7, 38.22)` in WGS84.
  The Espiel pilot route lies near longitude -5.01, west of it, so pinning `cordoba_pnoa`
  for the pilot stage area raises "does not cover area" until the provider's envelope
  includes the pilot area (owner: provider-specialist).
- **Corridor resolution.** The corridor step always asks for 0.5 m; with a 1.0 m DTM it
  fails ("upsampling is not allowed").
- **Canopy.** No `cordoba_pnoa` canopy provider exists.
- **`PointCloudProvider.fetch()`.** Not implemented for `cordoba_pnoa`: the cloud is read
  along the road only (`tiles()` / `read_near()`).

## 9. Attribution and licence

The providers state, in their `SourceInfo`:

- Licence: `Orden FOM/2807/2015 (compatible with CC BY 4.0)`.
- Attribution: `LiDAR-PNOA-cob3 - 2022-2025 © Organismo Autónomo Centro Nacional de
  Información Geográfica (CNIG), Calle General Ibáñez de Ibero, 3, 28003 Madrid, NIF ES
  Q2817024I, NIPO 798-20-071-1, DOI 10.7419/162.09.2020 (Orden FOM/2807/2015, compatible
  with CC BY 4.0)`.

Sources: `docs/pnoa/research/sources/tiles.md` (CNIG attribution formula, §2) and D-0036
(licence confirmed by the human). Raw LAZ files are never redistributed in the repository
(D-0009).

## 10. Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| `no prepared PNOA DTM found under .../processed/terrain (expected a *.tif with 'dtm' in its stem); run the PNOA preprocessing first` | No DTM candidate | Run the preprocessing `dtm` step into the data root |
| `requested resolution 0.5 m is finer than the native DTM resolution 1.0 m; upsampling is not allowed` | 1.0 m DTM in the 0.5 m corridor step | Prepare a 0.5 m DTM, or accept no fine corridor |
| `Cordoba PNOA terrain is served in EPSG:25830, not <crs>` | `[terrain] crs` is not EPSG:25830 | Set it to `EPSG:25830` |
| `terrain provider 'cordoba_pnoa' does not cover area '...'` | Area outside the envelope, not EPSG:25830, or no DTM | Check `PNOA_DATA_ROOT` and the prepared DTM; the envelope is a provider limitation |
| `no pointcloud provider covers area '...'` | No tile index (or no record) under the data root | Run the preprocessing `index` step |
| `no pointcloud provider 'cordoba_pnoa' (known: ...)` | Wrong id | Use the id the error lists |

## 11. References

- `docs/pnoa/integration/registration-smoke.md` (registration smoke note)
- `docs/pnoa/data-acquisition.md` (downloading the source tiles)
- `docs/pnoa/SPEC.md` sections 10, 11, 12, 18
- Ledger: D-0015 (providers), D-0027 (DATA_ROOT), D-0032 (CRS and vertical reference),
  D-0036 (licence)

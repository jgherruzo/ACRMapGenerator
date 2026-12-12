# ACR integration note: Córdoba PNOA providers (T-32)

## Providers and registration

The Córdoba PNOA providers self-register at import time, the same way every
other provider in this repository does:

- `src/acr_map_generator/sources/terrain/__init__.py` imports `cordoba_pnoa`
  (registered id `cordoba_pnoa`, kind `terrain`).
- `src/acr_map_generator/sources/pointcloud/__init__.py` imports `cordoba_pnoa`
  (registered id `cordoba_pnoa`, kind `pointcloud`).
- No canopy provider is registered: the v0.7.0 scenery path consumes the
  classified point cloud, not a canopy raster (T-16 superseded). A canopy
  `cordoba_pnoa` module is therefore not shipped; if a canopy product is
  required later it must report itself unavailable when no valid product
  exists (SPEC 10.2) rather than return an empty raster.

`core.registry._load()` imports `acr_map_generator.sources`, which imports each
kind package, so the providers appear in `registry.providers(kind)` and
`registry.get(kind, "cordoba_pnoa")` without any change to `core/registry.py`.

## Coverage is data-driven

- Terrain (`cordoba_pnoa`): `covers(area)` is true only when
  `<data_root>/processed/terrain/` holds at least one `*.tif` with `dtm` in
  its stem. Missing DTM -> the provider reports itself unavailable and
  selection falls through to the next provider (Copernicus DEM).
- Point cloud (`cordoba_pnoa`): `covers(area)` is true only when the tile
  index exists (`processed/metadata/tile_index.json`, with fallbacks) and
  holds at least one record, and the area is EPSG:25830 inside the pilot
  envelope. Missing index -> unavailable, tiles() empty, read_near() empty.

## Deterministic selection

`registry.select(kind, area, provider_id=None)` resolves in this order:

1. Explicit `provider_id` argument (CLI pin).
2. `area.sources[kind]` entry in the stage file (pinning in stage config).
3. First registered provider, in registration order, whose `covers(area)` is
   true. National providers (those with an envelope) are tried before
   worldwide fallbacks (no envelope), each group in registration order.

The Córdoba provider is registered alongside the existing providers of its
kind. Selection is guarded by its envelope, CRS and data existence, so it
never shadows a better-matching national provider for a non-Spanish area.

## Non-Spanish regression (V-04)

Adding `cordoba_pnoa` does not change selection for any non-Spanish area:
French (EPSG:2154) stages still resolve to `ign_lidarhd` / `ign_lidarhd_copc`,
Estonian stages to `estonia_maaruum`, Catalan to `icgc_met` / `icgc_lidar`,
and worldwide fallbacks to `copernicus_dem`. The smoke test
`tests/pnoa/test_registration_smoke.py` pins these outcomes and fails if a
future change reorders or shadows them.

## Configuration

Set the data root (human-owned `scripts/agents/runner.env` or the
environment) so it resolves outside `/mnt`:

```
PNOA_DATA_ROOT=$HOME/data/cordoba_pnoa   # or ACRMG_PNOA_DATA_ROOT
```

The provider also accepts an explicit override for tests:

```python
from acr_map_generator.sources.terrain.cordoba_pnoa import CordobaPnoaTerrain
p = CordobaPnoaTerrain(data_root="/path/to/data_root")
```

Pin a stage to the Córdoba provider in its stage file:

```toml
[sources]
terrain = "cordoba_pnoa"
pointcloud = "cordoba_pnoa"
```

Or on the CLI: `--terrain-provider cordoba_pnoa`.

No Stage IR or builder change is involved; the providers adapt prepared data
to the existing `GridProvider` / `PointCloudProvider` contracts.

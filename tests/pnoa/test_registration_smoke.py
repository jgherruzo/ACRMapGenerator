"""Synthetic registration smoke tests for the Cordoba PNOA providers (T-32, V-04).

No network and no real PNOA data: the only prepared data are a minimal
GeoTIFF DTM under ``processed/terrain/`` and a hand-built tile index under
``processed/metadata/`` in a tmp data root (same pattern as
``test_terrain_cordoba_pnoa.py`` / ``test_pointcloud_cordoba_pnoa.py``:
``PNOA_DATA_ROOT`` + ``_DATA_ROOT_OVERRIDE`` monkeypatches, heavy imports
inside the tests/helpers that need them).

The tests pin: self-registration of both ``cordoba_pnoa`` providers (and
their absence from canopy, deferred), deterministic registry order/identity,
coverage only where prepared data exist, explicit pinning (``provider_id``
and ``area.sources``), unchanged non-Spanish selection, and that selecting
``cordoba_pnoa`` without prepared data fails instead of silently succeeding.

Shorthand in the task brief vs the registered ids asserted here:
``estonia-maaruum`` -> ``ee_maaruum_dtm`` / ``ee_maaruum_laz``,
``icgc_lidar`` -> ``icgc_lidar_laz``, ``copernicus_dem`` ->
``copernicus_dem30`` (the ids actually registered in ``sources/``).
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

# Bbox/bounds of the synthetic tile, in EPSG:25830 (mirrors the pointcloud tests).
X0 = 340_000.0
Y0 = 4_230_000.0
_TILE_BOUNDS = {
    "min_x": X0,
    "min_y": Y0,
    "min_z": 100.0,
    "max_x": X0 + 200.0,
    "max_y": Y0 + 100.0,
    "max_z": 300.0,
}
_TILE_BBOX = (X0 - 10.0, Y0 - 10.0, X0 + 50.0, Y0 + 50.0)


def _registry_and_area():
    """Registry + Area, skipping when the heavy deps the providers import are absent."""
    pytest.importorskip("pyproj", reason="acr_map_generator.core.area requires pyproj")
    pytest.importorskip("rasterio", reason="cordoba_pnoa provider modules require rasterio")
    from acr_map_generator.core import registry
    from acr_map_generator.core.area import Area

    return registry, Area


def _area(
    name="cordoba_pnoa_smoke",
    title="Cordoba PNOA registration smoke area",
    west=-4.76,
    south=38.18,
    east=-4.74,
    north=38.20,
    crs="EPSG:25830",
    resolution=2.0,
    sources=None,
):
    """Area(name, title, west, south, east, north, crs, resolution, sources)."""
    _, Area = _registry_and_area()
    return Area(name, title, west, south, east, north, crs, resolution, dict(sources or {}))


def _cordoba_area(**overrides):
    return _area(**overrides)


def _write_minimal_dtm(data_root: Path) -> Path:
    """A tiny valid EPSG:25830 float32 DTM at processed/terrain/dtm.tif."""
    rasterio = pytest.importorskip("rasterio", reason="cordoba_pnoa terrain tests require rasterio")
    np = pytest.importorskip("numpy", reason="cordoba_pnoa terrain tests require numpy")
    from rasterio.transform import from_origin

    path = data_root / "processed" / "terrain" / "dtm.tif"
    path.parent.mkdir(parents=True, exist_ok=True)
    values = np.full((4, 4), 100.0, dtype=np.float32)
    profile = {
        "driver": "GTiff",
        "width": values.shape[1],
        "height": values.shape[0],
        "count": 1,
        "dtype": "float32",
        "crs": "EPSG:25830",
        "transform": from_origin(X0, Y0 + 8.0, 2.0, 2.0),
        "nodata": -9999.0,
    }
    with rasterio.open(path, "w", **profile) as dst:
        dst.write(values, 1)
    return path


def _write_tile_index(data_root: Path) -> Path:
    """A minimal tile index with one EPSG:25830 record (no LAZ needed to load it)."""
    path = data_root / "processed" / "metadata" / "tile_index.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    record = {
        "tile_id": "tile_a",
        "file": "tile_a.laz",
        "relative_path": "raw/laz/tile_a.laz",
        "source_crs": "EPSG:25830",
        "bounds": _TILE_BOUNDS,
    }
    path.write_text(
        json.dumps({"format": "pnoa_tile_index_v1", "tiles": [record]}), encoding="utf-8"
    )
    return path


@pytest.fixture
def data_root(tmp_path, monkeypatch) -> Path:
    """Tmp data root via PNOA_DATA_ROOT, with both modules' overrides cleared."""
    pytest.importorskip("pyproj", reason="acr_map_generator.core.area requires pyproj")
    pytest.importorskip("rasterio", reason="cordoba_pnoa provider modules require rasterio")
    from acr_map_generator.sources.pointcloud import cordoba_pnoa as pointcloud_module
    from acr_map_generator.sources.terrain import cordoba_pnoa as terrain_module

    root = tmp_path / "data"
    monkeypatch.setenv("PNOA_DATA_ROOT", str(root))
    monkeypatch.delenv("ACRMG_PNOA_DATA_ROOT", raising=False)
    monkeypatch.setattr(terrain_module, "_DATA_ROOT_OVERRIDE", None)
    monkeypatch.setattr(pointcloud_module, "_DATA_ROOT_OVERRIDE", None)
    return root


@pytest.fixture
def terrain_provider(data_root):
    """The terrain registry singleton, pointed at the tmp data root (restored after)."""
    registry, _ = _registry_and_area()
    provider = registry.get("terrain", "cordoba_pnoa")
    saved_root = provider._data_root
    provider.data_root = data_root
    yield provider
    provider.data_root = saved_root


@pytest.fixture
def pointcloud_provider(data_root):
    """The pointcloud registry singleton, pointed at the tmp data root (restored after)."""
    registry, _ = _registry_and_area()
    provider = registry.get("pointcloud", "cordoba_pnoa")
    saved_root = provider._data_root
    provider.data_root = data_root
    yield provider
    provider.data_root = saved_root


# ---------------------------------------------------------------------------
# 1. Self-registration
# ---------------------------------------------------------------------------


def test_terrain_cordoba_self_registration():
    registry, _ = _registry_and_area()
    from acr_map_generator.sources.terrain.cordoba_pnoa import CordobaPnoaTerrain

    provider = registry.get("terrain", "cordoba_pnoa")

    assert isinstance(provider, CordobaPnoaTerrain)
    assert provider.info.id == "cordoba_pnoa"
    assert provider.info.kind == "terrain"
    assert provider.info.crs == "EPSG:25830"
    assert "cordoba_pnoa" in [p.info.id for p in registry.providers("terrain")]


def test_pointcloud_cordoba_self_registration():
    registry, _ = _registry_and_area()
    from acr_map_generator.sources.pointcloud.cordoba_pnoa import CordobaPnoaPointCloud

    provider = registry.get("pointcloud", "cordoba_pnoa")

    assert isinstance(provider, CordobaPnoaPointCloud)
    assert provider.info.id == "cordoba_pnoa"
    assert provider.info.kind == "pointcloud"
    assert provider.info.crs == "EPSG:25830"
    assert "cordoba_pnoa" in [p.info.id for p in registry.providers("pointcloud")]


def test_cordoba_pnoa_not_registered_for_canopy():
    registry, _ = _registry_and_area()

    # Canopy is deferred: no cordoba provider there, and get() says so.
    assert "cordoba_pnoa" not in [p.info.id for p in registry.providers("canopy")]
    with pytest.raises(KeyError, match="cordoba_pnoa"):
        registry.get("canopy", "cordoba_pnoa")


# ---------------------------------------------------------------------------
# 2. Determinism
# ---------------------------------------------------------------------------


def test_providers_terrain_ids_deterministic_across_calls():
    registry, _ = _registry_and_area()

    first = [p.info.id for p in registry.providers("terrain")]
    second = [p.info.id for p in registry.providers("terrain")]

    assert first == second
    assert "cordoba_pnoa" in first


@pytest.mark.parametrize("kind,provider_id", [("terrain", "cordoba_pnoa"), ("pointcloud", "cordoba_pnoa")])
def test_registry_get_returns_same_object(kind, provider_id):
    registry, _ = _registry_and_area()

    assert registry.get(kind, provider_id) is registry.get(kind, provider_id)


# ---------------------------------------------------------------------------
# 3. Coverage only where prepared data exist
# ---------------------------------------------------------------------------


def test_terrain_covers_false_without_dtm_true_with_minimal_dtm(terrain_provider, data_root):
    area = _cordoba_area()
    assert terrain_provider.covers(area) is False

    _write_minimal_dtm(data_root)

    assert terrain_provider.covers(area) is True


def test_pointcloud_covers_false_without_index_and_index_loading_works(
    pointcloud_provider, data_root, tmp_path
):
    area = _cordoba_area()
    assert pointcloud_provider.covers(area) is False
    assert pointcloud_provider.tiles(_TILE_BBOX, tmp_path / "cache") == []

    _write_tile_index(data_root)

    assert pointcloud_provider.covers(area) is True
    tiles = pointcloud_provider.tiles(_TILE_BBOX, tmp_path / "cache")
    assert [t["tile_id"] for t in tiles] == ["tile_a"]
    assert tiles[0]["bounds"] == _TILE_BOUNDS
    assert tiles[0]["url"].endswith("tile_a.laz")


# ---------------------------------------------------------------------------
# 4. Explicit pinning (with prepared data present)
# ---------------------------------------------------------------------------


def test_select_terrain_by_provider_id_with_dtm(terrain_provider, data_root):
    _write_minimal_dtm(data_root)
    area = _cordoba_area()

    registry, _ = _registry_and_area()
    selected = registry.select("terrain", area, provider_id="cordoba_pnoa")

    assert selected is terrain_provider
    assert selected.info.id == "cordoba_pnoa"


def test_select_terrain_via_area_sources_pinning_with_dtm(terrain_provider, data_root):
    _write_minimal_dtm(data_root)
    registry, _ = _registry_and_area()
    area = _cordoba_area(sources={"terrain": "cordoba_pnoa"})

    selected = registry.select("terrain", area)

    assert selected is terrain_provider
    assert selected.info.id == "cordoba_pnoa"


def test_select_pointcloud_via_area_sources_pinning_with_index(pointcloud_provider, data_root):
    _write_tile_index(data_root)
    registry, _ = _registry_and_area()
    area = _cordoba_area(sources={"pointcloud": "cordoba_pnoa"})

    selected = registry.select("pointcloud", area)
    by_id = registry.select("pointcloud", _cordoba_area(), provider_id="cordoba_pnoa")

    assert selected is pointcloud_provider
    assert by_id is pointcloud_provider


# ---------------------------------------------------------------------------
# 6. Missing data: selecting cordoba_pnoa is not silently allowed
# ---------------------------------------------------------------------------


def test_select_cordoba_terrain_without_dtm_raises(terrain_provider):
    registry, _ = _registry_and_area()
    area = _cordoba_area()

    assert terrain_provider.covers(area) is False
    with pytest.raises(ValueError, match="does not cover"):
        registry.select("terrain", area, provider_id="cordoba_pnoa")
    with pytest.raises(ValueError, match="does not cover"):
        registry.select("terrain", _cordoba_area(sources={"terrain": "cordoba_pnoa"}))


def test_select_cordoba_pointcloud_without_index_raises(pointcloud_provider):
    registry, _ = _registry_and_area()
    area = _cordoba_area()

    assert pointcloud_provider.covers(area) is False
    with pytest.raises(ValueError, match="does not cover"):
        registry.select("pointcloud", area, provider_id="cordoba_pnoa")
    with pytest.raises(ValueError, match="does not cover"):
        registry.select("pointcloud", _cordoba_area(sources={"pointcloud": "cordoba_pnoa"}))


def test_auto_select_terrain_without_dtm_is_not_cordoba(terrain_provider):
    registry, _ = _registry_and_area()

    selected = registry.select("terrain", _cordoba_area())

    assert selected.info.id != "cordoba_pnoa"


# ---------------------------------------------------------------------------
# 5. Non-Spanish regression (V-04): other routes keep their own providers,
#    and the Cordoba providers never cover those areas.
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "west,south,east,north,crs,resolution,terrain_id,pointcloud_id",
    [
        # France (EPSG:2154)
        (3.08, 44.88, 3.10, 44.90, "EPSG:2154", 1.0, "ign_lidarhd", "ign_lidarhd_copc"),
        # Estonia (EPSG:3301): estonia_maaruum modules register ee_maaruum_* ids
        (26.45, 58.0, 26.5, 58.05, "EPSG:3301", 1.0, "ee_maaruum_dtm", "ee_maaruum_laz"),
        # Catalonia (EPSG:25831): icgc_lidar module registers icgc_lidar_laz
        (2.20, 41.90, 2.26, 41.95, "EPSG:25831", 1.0, "icgc_met", "icgc_lidar_laz"),
        # Worldwide fallback: copernicus_dem module registers copernicus_dem30
        (-60.1, -15.1, -60.0, -15.0, "EPSG:31981", 1.0, "copernicus_dem30", None),
    ],
    ids=["france", "estonia", "catalonia", "worldwide"],
)
def test_non_spanish_regression_selection_unchanged(
    terrain_provider,
    pointcloud_provider,
    data_root,
    west,
    south,
    east,
    north,
    crs,
    resolution,
    terrain_id,
    pointcloud_id,
):
    registry, _ = _registry_and_area()
    area = _area(
        name="regression_smoke",
        title="Non-Spanish regression smoke area",
        west=west,
        south=south,
        east=east,
        north=north,
        crs=crs,
        resolution=resolution,
    )

    # Cordoba providers must not claim these areas, with or without prepared data.
    assert terrain_provider.covers(area) is False
    assert pointcloud_provider.covers(area) is False
    assert registry.select("terrain", area).info.id == terrain_id
    if pointcloud_id is not None:
        assert registry.select("pointcloud", area).info.id == pointcloud_id

    _write_minimal_dtm(data_root)
    _write_tile_index(data_root)
    assert terrain_provider.covers(area) is False
    assert pointcloud_provider.covers(area) is False
    assert registry.select("terrain", area).info.id == terrain_id
    if pointcloud_id is not None:
        assert registry.select("pointcloud", area).info.id == pointcloud_id

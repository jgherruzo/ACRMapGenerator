"""Synthetic tests for the Córdoba PNOA point-cloud provider.

Mirror of ``test_terrain_cordoba_pnoa.py`` for
``acr_map_generator.sources.pointcloud.cordoba_pnoa.CordobaPnoaPointCloud``
(alias ``CordobaPnoa``, registered id ``"cordoba_pnoa"``, kind
``"pointcloud"``).  The provider is exercised only against tiny synthetic
LAZ tiles written with laspy under ``tmp_path`` (EPSG:25830, known
coordinates / classes / intensities / returns, plus points far from the
line) and a hand-built tile index at
``<data_root>/processed/metadata/tile_index.json``: no network and no real
PNOA data.  The tests pin registry selection by id, ``tiles()`` bbox
intersection and source-CRS handling, ``read_near()`` returning the full
Points (x, y, z, intensity, classification, last_return) filtered by band,
and the empty-Points failure states (missing file, missing index, indexed
bounds far beyond the band).
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

laspy = pytest.importorskip("laspy", reason="cordoba_pnoa pointcloud tests require laspy")
pyproj = pytest.importorskip("pyproj", reason="acr_map_generator.core.area requires pyproj")

import numpy as np  # noqa: E402

from acr_map_generator.core import registry  # noqa: E402
from acr_map_generator.core.area import Area  # noqa: E402
from acr_map_generator.core.copc import Points  # noqa: E402
from acr_map_generator.sources.pointcloud import cordoba_pnoa as cordoba_module  # noqa: E402
from acr_map_generator.sources.pointcloud.cordoba_pnoa import (  # noqa: E402
    CordobaPnoa,
    CordobaPnoaPointCloud,
)

X0 = 340_000.0
Y0 = 4_230_000.0
# Local (metres from X0/Y0) synthetic points.  The first three sit on/near
# _LINE, the last two are far from it and must be dropped by the band filter.
_X_LOCAL = [0.0, 10.0, 20.0, 100.0, 200.0]
_Y_LOCAL = [0.0, 1.0, 0.0, 100.0, 0.0]
_Z = [100.0, 101.5, 102.0, 200.0, 300.0]
_INTENSITY = [111, 222, 333, 444, 555]
_CLASSIFICATION = [2, 3, 6, 2, 5]  # ground, vegetation, building, ground, vegetation
_RETURN_NUMBER = [1, 1, 2, 1, 1]
_NUMBER_OF_RETURNS = [1, 2, 2, 1, 1]
# Sampled every 2 m, as the pipeline samples the line: laz.near measures to vertices, not segments.
_LINE = np.array([[X0 + t, Y0] for t in range(0, 21, 2)], dtype=float)
_BAND = 5.0
_OVERLAP_BBOX = (X0 - 10.0, Y0 - 10.0, X0 + 50.0, Y0 + 50.0)


def _bounds(dx=0.0, dy=0.0):
    return {
        "min_x": X0 + dx + min(_X_LOCAL),
        "min_y": Y0 + dy + min(_Y_LOCAL),
        "min_z": min(_Z),
        "max_x": X0 + dx + max(_X_LOCAL),
        "max_y": Y0 + dy + max(_Y_LOCAL),
        "max_z": max(_Z),
    }


def _write_laz(data_root: Path, name="tile_a", *, point_format=3, dx=0.0, dy=0.0) -> Path:
    """Write a tiny synthetic tile under ``<data_root>/raw/laz/``; prefer LAZ, fall back to LAS."""
    folder = data_root / "raw" / "laz"
    folder.mkdir(parents=True, exist_ok=True)
    version = "1.2" if point_format == 3 else "1.4"
    header = laspy.LasHeader(point_format=point_format, version=version)
    header.scales = np.array([0.001, 0.001, 0.001])
    # Offsets at the tile origin: absolute Y (~4.23e6) would overflow int32 at mm scale.
    header.offsets = np.array([X0, Y0, 0.0], dtype=float)
    header.add_crs(pyproj.CRS.from_epsg(25830))

    las = laspy.LasData(header)
    las.x = X0 + dx + np.asarray(_X_LOCAL, dtype=float)
    las.y = Y0 + dy + np.asarray(_Y_LOCAL, dtype=float)
    las.z = np.asarray(_Z, dtype=float)
    las.classification = np.asarray(_CLASSIFICATION, dtype=np.uint8)
    las.intensity = np.asarray(_INTENSITY, dtype=np.uint16)
    las.return_number = np.asarray(_RETURN_NUMBER, dtype=np.uint8)
    las.number_of_returns = np.asarray(_NUMBER_OF_RETURNS, dtype=np.uint8)
    las.update_header()

    try:
        path = folder / f"{name}.laz"
        las.write(path)
        return path
    except Exception:  # no LAZ backend (lazrs) in this environment
        path = folder / f"{name}.las"
        las.write(path)
        return path


def _record(data_root: Path, laz_path: Path, *, tile_id="tile_a", source_crs="EPSG:25830", bounds=None):
    rec = {
        "tile_id": tile_id,
        "file": laz_path.name,
        "relative_path": laz_path.relative_to(data_root).as_posix(),
        "bounds": _bounds() if bounds is None else bounds,
    }
    if source_crs is not None:
        rec["source_crs"] = source_crs
    return rec


def _write_index(data_root: Path, records) -> Path:
    path = data_root / "processed" / "metadata" / "tile_index.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"format": "pnoa_tile_index_v1", "tiles": records}), encoding="utf-8")
    return path


def _setup_tile(data_root: Path, name="tile_a", *, point_format=3, source_crs="EPSG:25830", bounds=None):
    """One written LAZ plus a tile index holding its record. Returns (laz_path, record)."""
    laz_path = _write_laz(data_root, name, point_format=point_format)
    rec = _record(data_root, laz_path, tile_id=name, source_crs=source_crs, bounds=bounds)
    _write_index(data_root, [rec])
    return laz_path, rec


def _setup_two_tiles(data_root: Path):
    """tile_a at the base extent, tile_b shifted 10 km east/north. Returns (path_a, path_b, rec_a, rec_b)."""
    path_a = _write_laz(data_root, "tile_a")
    path_b = _write_laz(data_root, "tile_b", dx=10_000.0, dy=10_000.0)
    rec_a = _record(data_root, path_a, tile_id="tile_a")
    rec_b = _record(data_root, path_b, tile_id="tile_b", bounds=_bounds(dx=10_000.0, dy=10_000.0))
    _write_index(data_root, [rec_a, rec_b])
    return path_a, path_b, rec_a, rec_b


def _area(**overrides) -> Area:
    kwargs = {
        "name": "cordoba_pnoa_test",
        "title": "Cordoba PNOA pointcloud test area",
        "west": -4.76,
        "south": 38.18,
        "east": -4.74,
        "north": 38.20,
        "crs": "EPSG:25830",
        "resolution": 2.0,
    }
    kwargs.update(overrides)
    return Area(**kwargs)


def _assert_empty(points: Points):
    for field in ("x", "y", "z", "intensity", "classification", "last_return"):
        assert len(getattr(points, field)) == 0, field


@pytest.fixture
def data_root(tmp_path, monkeypatch) -> Path:
    """Data root resolved through PNOA_DATA_ROOT (the ACRMG_* spelling removed)."""
    root = tmp_path / "data"
    monkeypatch.setenv("PNOA_DATA_ROOT", str(root))
    monkeypatch.delenv("ACRMG_PNOA_DATA_ROOT", raising=False)
    monkeypatch.setattr(cordoba_module, "_DATA_ROOT_OVERRIDE", None)
    return root


@pytest.fixture
def registered_provider(data_root):
    """The registry singleton, pointed at the tmp data root via its setter."""
    provider = registry.get("pointcloud", "cordoba_pnoa")
    saved_root = provider._data_root  # restore exactly, including None (env resolution)
    provider.data_root = data_root
    yield provider
    provider.data_root = saved_root


# ---------------------------------------------------------------------------
# Registry selection by id
# ---------------------------------------------------------------------------


def test_registry_get_by_id():
    provider = registry.get("pointcloud", "cordoba_pnoa")

    assert isinstance(provider, CordobaPnoaPointCloud)
    assert CordobaPnoa is CordobaPnoaPointCloud
    assert provider.info.id == "cordoba_pnoa"
    assert provider.info.kind == "pointcloud"
    assert provider.info.crs == "EPSG:25830"


def test_registry_select_by_id_with_index(registered_provider, data_root):
    _setup_tile(data_root)
    area = _area()

    selected = registry.select("pointcloud", area, provider_id="cordoba_pnoa")

    assert selected is registered_provider
    assert selected.covers(area) is True


def test_registry_select_by_id_without_index_raises(registered_provider):
    # No tile index at all: coverage is false even for an in-envelope EPSG:25830 area.
    assert registered_provider.covers(_area()) is False
    with pytest.raises(ValueError, match="does not cover"):
        registry.select("pointcloud", _area(), provider_id="cordoba_pnoa")


def test_covers_rejects_area_in_wrong_crs(registered_provider, data_root):
    _setup_tile(data_root)

    assert registered_provider.covers(_area()) is True
    assert registered_provider.covers(_area(crs="EPSG:4326")) is False
    with pytest.raises(ValueError, match="does not cover"):
        registry.select("pointcloud", _area(crs="EPSG:4326"), provider_id="cordoba_pnoa")


def test_data_root_via_env(tmp_path, data_root):
    laz_path, _rec = _setup_tile(data_root)

    # No instance override: data_root must come from PNOA_DATA_ROOT.
    provider = CordobaPnoaPointCloud()
    assert provider.data_root == data_root

    cache = tmp_path / "cache"
    tile = provider.tiles(_OVERLAP_BBOX, cache)[0]
    assert tile["url"] == str(laz_path)
    points, _cost = provider.read_near(tile["url"], _LINE, _BAND, cache)
    assert len(points.x) == 3


# ---------------------------------------------------------------------------
# tiles(): bbox intersection
# ---------------------------------------------------------------------------


def test_tiles_intersecting_bbox_resolves_url(tmp_path, data_root):
    path_a, _path_b, rec_a, _rec_b = _setup_two_tiles(data_root)
    provider = CordobaPnoaPointCloud(data_root=data_root)

    tiles = provider.tiles(_OVERLAP_BBOX, tmp_path / "cache")

    assert [t["tile_id"] for t in tiles] == ["tile_a"]
    tile = tiles[0]
    assert tile["name"] == "tile_a"
    assert tile["url"] == str(path_a)
    assert Path(tile["url"]).is_file()
    assert tile["bounds"] == rec_a["bounds"]


def test_tiles_overlapping_both_and_neither(tmp_path, data_root):
    _setup_two_tiles(data_root)
    provider = CordobaPnoaPointCloud(data_root=data_root)
    cache = tmp_path / "cache"

    both = provider.tiles((X0 - 10.0, Y0 - 10.0, X0 + 20_000.0, Y0 + 20_000.0), cache)
    assert [t["tile_id"] for t in both] == ["tile_a", "tile_b"]

    neither = provider.tiles((X0 + 50_000.0, Y0 + 50_000.0, X0 + 51_000.0, Y0 + 51_000.0), cache)
    assert neither == []


def test_tiles_touching_edge_intersects_just_beyond_misses(tmp_path, data_root):
    _laz_path, rec = _setup_tile(data_root)
    provider = CordobaPnoaPointCloud(data_root=data_root)
    cache = tmp_path / "cache"
    max_x = rec["bounds"]["max_x"]

    touching = provider.tiles((max_x, Y0, max_x + 10.0, Y0 + 10.0), cache)
    assert [t["tile_id"] for t in touching] == ["tile_a"]

    beyond = provider.tiles((max_x + 1.0, Y0, max_x + 11.0, Y0 + 10.0), cache)
    assert beyond == []


# ---------------------------------------------------------------------------
# tiles(): source-CRS handling
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "source_crs,kept",
    [
        ("EPSG:25830", True),
        ("UNCONFIRMED", True),  # unconfirmed CRS tiles are kept, never guessed at
        (None, True),  # no source_crs key at all
        ("EPSG:4326", False),  # confirmed but wrong CRS: skipped
        ("EPSG:25831", False),  # confirmed neighbouring UTM zone: skipped
    ],
)
def test_tiles_source_crs_filter(tmp_path, data_root, source_crs, kept):
    _setup_tile(data_root, source_crs=source_crs)
    provider = CordobaPnoaPointCloud(data_root=data_root)

    tiles = provider.tiles(_OVERLAP_BBOX, tmp_path / "cache")

    assert [t["tile_id"] for t in tiles] == (["tile_a"] if kept else [])


def test_written_laz_header_crs_is_25830(data_root):
    laz_path, _rec = _setup_tile(data_root)

    with laspy.open(laz_path) as las:
        crs = las.header.parse_crs()
        assert crs is not None
        assert crs.to_epsg() == 25830


# ---------------------------------------------------------------------------
# read_near(): full Points, filtered by band
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("point_format", [3, 6])
def test_read_near_returns_full_points_filtered_by_band(tmp_path, data_root, point_format):
    _setup_tile(data_root, point_format=point_format)
    provider = CordobaPnoaPointCloud(data_root=data_root)
    cache = tmp_path / "cache"
    tile = provider.tiles(_OVERLAP_BBOX, cache)[0]

    points, cost = provider.read_near(tile["url"], _LINE, _BAND, cache)

    assert cost == {"chunks": 1, "requests": 0, "bytes": 0, "cached": 1}
    assert isinstance(points, Points)
    # Near points kept (all classes, never ground-only), far points dropped.
    assert {len(getattr(points, f)) for f in ("x", "y", "z", "intensity", "classification", "last_return")} == {3}
    np.testing.assert_allclose(points.x, [X0, X0 + 10.0, X0 + 20.0], atol=1e-3)
    np.testing.assert_allclose(points.y, [Y0, Y0 + 1.0, Y0], atol=1e-3)
    np.testing.assert_allclose(points.z, [100.0, 101.5, 102.0], atol=1e-3)
    assert list(points.intensity) == [111, 222, 333]
    assert list(points.classification) == [2, 3, 6]
    assert [bool(v) for v in points.last_return] == [True, False, True]
    assert 444 not in list(points.intensity)
    assert 555 not in list(points.intensity)


# ---------------------------------------------------------------------------
# read_near() / coverage: empty failure states
# ---------------------------------------------------------------------------


def test_read_near_missing_file_returns_empty(tmp_path, data_root):
    # Index record present but the LAZ itself was never written.
    rec = _record(data_root, data_root / "raw" / "laz" / "tile_a.laz", tile_id="tile_a")
    _write_index(data_root, [rec])
    provider = CordobaPnoaPointCloud(data_root=data_root)
    cache = tmp_path / "cache"

    tile = provider.tiles(_OVERLAP_BBOX, cache)[0]  # tiles() is index-based: still listed
    assert not Path(tile["url"]).exists()

    points, cost = provider.read_near(tile["url"], _LINE, _BAND, cache)
    _assert_empty(points)
    assert cost["chunks"] == 0


def test_missing_index_covers_false_tiles_empty_and_read_near_empty(tmp_path, registered_provider, data_root):
    _write_laz(data_root)  # LAZ on disk, but no processed/metadata/tile_index.json
    cache = tmp_path / "cache"

    assert registered_provider.covers(_area()) is False
    assert registered_provider.tiles(_OVERLAP_BBOX, cache) == []
    # A bare tile id only resolves to raw/laz/<file> through an index record;
    # without one there is nothing to read.
    points, cost = registered_provider.read_near("tile_a", _LINE, _BAND, cache)
    _assert_empty(points)
    assert cost["chunks"] == 0


def test_read_near_indexed_bounds_far_beyond_band_returns_empty(tmp_path, data_root):
    # The LAZ points sit on _LINE, but the indexed bounds are 100 km away:
    # read_near trusts the index and reads nothing.
    far_bounds = _bounds(dx=100_000.0, dy=100_000.0)
    _setup_tile(data_root, bounds=far_bounds)
    provider = CordobaPnoaPointCloud(data_root=data_root)
    cache = tmp_path / "cache"

    assert provider.tiles(_OVERLAP_BBOX, cache) == []
    tile = provider.tiles((X0 + 99_000.0, Y0 + 99_000.0, X0 + 101_000.0, Y0 + 101_000.0), cache)[0]

    points, cost = provider.read_near(tile["url"], _LINE, _BAND, cache)
    _assert_empty(points)
    assert cost["chunks"] == 0

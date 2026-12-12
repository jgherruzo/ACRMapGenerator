"""Synthetic tests for the Cordoba PNOA terrain provider (T-30).

The provider is exercised only against a tiny float32 DTM written under
``tmp_path`` (EPSG:25830, nodata -9999, a known plane): no network and no
real PNOA data.  The tests pin registry selection by id, ``fetch_bbox``
output (CRS / resolution / bounds / values, native and coarser), the
no-upsampling and CRS-mismatch guards, the missing-DTM failure state, and
finest-candidate DTM discovery under ``<data_root>/processed/terrain/``.
"""

from __future__ import annotations

from pathlib import Path

import pytest

rasterio = pytest.importorskip("rasterio", reason="cordoba_pnoa terrain tests require rasterio")
pytest.importorskip("pyproj", reason="acr_map_generator.core.area requires pyproj")

import numpy as np  # noqa: E402
from rasterio.transform import from_origin  # noqa: E402

from acr_map_generator.core import registry  # noqa: E402
from acr_map_generator.core.area import Area  # noqa: E402
from acr_map_generator.sources.terrain import cordoba_pnoa as cordoba_module  # noqa: E402
from acr_map_generator.sources.terrain.cordoba_pnoa import CordobaPnoaTerrain  # noqa: E402

LEFT = 340_000.0
TOP = 4_230_000.0
SRC_RES = 2.0
CELLS = 10
BBOX = (LEFT, TOP - CELLS * SRC_RES, LEFT + CELLS * SRC_RES, TOP)
SOURCE_NODATA = -9999.0
# warp.write_grid writes its own nodata (-99999.0), not the source's -9999.
OUTPUT_NODATA = -99999.0


def _plane(rows=CELLS, cols=CELLS):
    """Known plane, distinct in both axes so a flipped/shifted grid fails."""
    r, c = np.mgrid[0:rows, 0:cols]
    return (100.0 + 2.0 * c + 5.0 * r).astype(np.float32)


def _write_raster(path: Path, values: np.ndarray, res: float) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    profile = {
        "driver": "GTiff",
        "width": values.shape[1],
        "height": values.shape[0],
        "count": 1,
        "dtype": "float32",
        "crs": "EPSG:25830",
        "transform": from_origin(LEFT, TOP, res, res),
        "nodata": SOURCE_NODATA,
    }
    with rasterio.open(path, "w", **profile) as dst:
        dst.write(values.astype(np.float32), 1)
    return path


def _write_dtm(data_root: Path, name="dtm.tif", *, res=SRC_RES, values=None) -> Path:
    if values is None:
        values = _plane()
    return _write_raster(data_root / "processed" / "terrain" / name, values, res)


def _area(**overrides) -> Area:
    kwargs = {
        "name": "cordoba_pnoa_test",
        "title": "Cordoba PNOA terrain test area",
        "west": -4.76,
        "south": 38.18,
        "east": -4.74,
        "north": 38.20,
        "crs": "EPSG:25830",
        "resolution": SRC_RES,
    }
    kwargs.update(overrides)
    return Area(**kwargs)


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
    provider = registry.get("terrain", "cordoba_pnoa")
    saved_root = provider._data_root  # restore exactly, including None (env resolution)
    provider.data_root = data_root
    yield provider
    provider.data_root = saved_root


# ---------------------------------------------------------------------------
# Registry selection by id
# ---------------------------------------------------------------------------


def test_registry_get_by_id():
    provider = registry.get("terrain", "cordoba_pnoa")

    assert isinstance(provider, CordobaPnoaTerrain)
    assert provider.info.id == "cordoba_pnoa"
    assert provider.info.kind == "terrain"
    assert provider.info.crs == "EPSG:25830"


def test_registry_select_by_id_with_dtm(registered_provider, data_root):
    _write_dtm(data_root)
    area = _area()

    selected = registry.select("terrain", area, provider_id="cordoba_pnoa")

    assert selected is registered_provider
    assert selected.covers(area) is True


def test_registry_select_by_id_without_dtm_raises(registered_provider):
    with pytest.raises(ValueError, match="does not cover"):
        registry.select("terrain", _area(), provider_id="cordoba_pnoa")


# ---------------------------------------------------------------------------
# fetch_bbox: happy paths (values must come from the synthetic source)
# ---------------------------------------------------------------------------


def test_fetch_bbox_native_res_crs_bounds_and_values(tmp_path, data_root):
    expected = _plane()
    _write_dtm(data_root, values=expected)

    provider = CordobaPnoaTerrain()
    provider.data_root = data_root
    out = tmp_path / "out" / "terrain.tif"
    result = provider.fetch_bbox(BBOX, SRC_RES, out, crs="EPSG:25830")

    assert result == out
    assert out.is_file()
    with rasterio.open(out) as ds:
        assert ds.dtypes == ("float32",)
        assert ds.count == 1
        assert ds.crs is not None and ds.crs.to_epsg() == 25830
        assert ds.res == pytest.approx((SRC_RES, SRC_RES))
        assert tuple(ds.bounds) == pytest.approx(BBOX)
        assert ds.nodata == pytest.approx(OUTPUT_NODATA)
        data = ds.read(1)
    assert data.shape == (CELLS, CELLS)
    np.testing.assert_allclose(data, expected, atol=1e-4)


def test_fetch_bbox_via_env_data_root_extracts_sub_bbox(data_root):
    expected = _plane()
    _write_dtm(data_root, values=expected)

    # No instance override: data_root must come from PNOA_DATA_ROOT.
    provider = CordobaPnoaTerrain()
    assert provider.data_root == data_root

    sub_bbox = (LEFT + 4.0, TOP - 12.0, LEFT + 12.0, TOP - 4.0)  # source rows/cols 2:6
    out = data_root.parent / "out" / "sub.tif"
    result = provider.fetch_bbox(sub_bbox, SRC_RES, out)  # crs defaults to EPSG:25830

    assert result == out
    with rasterio.open(out) as ds:
        assert ds.crs.to_epsg() == 25830
        assert tuple(ds.bounds) == pytest.approx(sub_bbox)
        data = ds.read(1)
    assert data.shape == (4, 4)
    np.testing.assert_allclose(data, expected[2:6, 2:6], atol=1e-4)


def test_fetch_bbox_coarser_res_is_allowed(tmp_path, data_root):
    _write_dtm(data_root, values=_plane())

    provider = CordobaPnoaTerrain(data_root=data_root)
    out = tmp_path / "out" / "coarse.tif"
    result = provider.fetch_bbox(BBOX, 4.0, out, crs="EPSG:25830")

    assert result == out
    with rasterio.open(out) as ds:
        assert ds.res == pytest.approx((4.0, 4.0))
        assert tuple(ds.bounds) == pytest.approx(BBOX)
        data = ds.read(1)
    assert data.shape == (5, 5)
    # Bilinear sampling of the plane at each 4 m cell centre (source index
    # 2*r + 0.5, 2*c + 0.5): 100 + 2*(2c + 0.5) + 5*(2r + 0.5).  GDAL's kernel
    # renormalises at the raster border, so edge cells deviate a little;
    # the interior must match the plane exactly.
    r, c = np.mgrid[0:5, 0:5]
    expected = 103.5 + 4.0 * c + 10.0 * r
    np.testing.assert_allclose(data[1:-1, 1:-1], expected[1:-1, 1:-1], atol=1e-3)
    np.testing.assert_allclose(data, expected, atol=2.0)


# ---------------------------------------------------------------------------
# fetch_bbox: guards
# ---------------------------------------------------------------------------


def test_fetch_bbox_refuses_upsampling(tmp_path, data_root):
    _write_dtm(data_root)  # native 2 m

    provider = CordobaPnoaTerrain(data_root=data_root)
    out = tmp_path / "out" / "upsampled.tif"

    with pytest.raises(ValueError, match="finer than the native"):
        provider.fetch_bbox(BBOX, 1.0, out, crs="EPSG:25830")
    assert not out.exists()


@pytest.mark.parametrize("crs", ["EPSG:4326", "EPSG:25831"])
def test_fetch_bbox_rejects_crs_mismatch(tmp_path, data_root, crs):
    _write_dtm(data_root)

    provider = CordobaPnoaTerrain(data_root=data_root)
    out = tmp_path / "out" / "wrong_crs.tif"

    with pytest.raises(ValueError, match="EPSG:25830"):
        provider.fetch_bbox(BBOX, SRC_RES, out, crs=crs)
    assert not out.exists()


# ---------------------------------------------------------------------------
# Missing DTM failure state
# ---------------------------------------------------------------------------


def test_missing_dtm_covers_false_and_fetch_raises(tmp_path, registered_provider):
    out = tmp_path / "out" / "missing.tif"

    assert registered_provider.covers(_area()) is False
    with pytest.raises(RuntimeError, match="no prepared PNOA DTM"):
        registered_provider.fetch_bbox(BBOX, SRC_RES, out, crs="EPSG:25830")
    assert not out.exists()


def test_non_dtm_tif_is_not_discovered(tmp_path, data_root):
    _write_dtm(data_root, name="dsm.tif", res=1.0, values=np.full((20, 20), 123.0, np.float32))

    provider = CordobaPnoaTerrain(data_root=data_root)
    out = tmp_path / "out" / "dsm_only.tif"

    assert provider.covers(_area()) is False
    with pytest.raises(RuntimeError, match="no prepared PNOA DTM"):
        provider.fetch_bbox(BBOX, SRC_RES, out, crs="EPSG:25830")
    assert not out.exists()


# ---------------------------------------------------------------------------
# DTM discovery: finest native resolution wins
# ---------------------------------------------------------------------------


def test_discovery_picks_finest_candidate(tmp_path, data_root):
    _write_dtm(data_root, name="dtm_coarse.tif", res=4.0, values=np.full((5, 5), 999.0, np.float32))
    _write_dtm(data_root, name="dtm.tif", res=2.0, values=_plane())
    _write_dtm(data_root, name="dtm_fine.tif", res=1.0, values=np.full((20, 20), 42.0, np.float32))
    # Distractor: finest of all, but "dtm" is not in its stem, so it must be ignored.
    _write_dtm(data_root, name="dsm.tif", res=0.5, values=np.full((40, 40), 123.0, np.float32))

    provider = CordobaPnoaTerrain(data_root=data_root)
    out = tmp_path / "out" / "finest.tif"
    # 1 m is finer than the coarse (4 m) and mid (2 m) candidates: it can only
    # succeed, with the 42 m values, if the 1 m dtm_fine.tif was picked.
    result = provider.fetch_bbox(BBOX, 1.0, out, crs="EPSG:25830")

    assert result == out
    with rasterio.open(out) as ds:
        assert ds.res == pytest.approx((1.0, 1.0))
        assert tuple(ds.bounds) == pytest.approx(BBOX)
        data = ds.read(1)
    assert data.shape == (20, 20)
    np.testing.assert_allclose(data, 42.0, atol=1e-4)

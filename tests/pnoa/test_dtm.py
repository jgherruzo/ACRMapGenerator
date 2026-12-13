"""Synthetic tests for ``pnoa_preprocessor.dtm`` (SPEC 5, 9.4; T-21).

All fixtures are tiny LAS/LAZ tiles written under ``tmp_path``: no network, no
real PNOA data, no ``/mnt``.  The tests pin the behaviour the module documents:
class-2-only ground filtering, the 4 ground pts/m^2 resolution rule (0.5 m only
when *every* tile supports it, otherwise the 1.0 m fallback, never upsampling),
windowed generation with an edge margin, the measured IDW-vs-linear comparison,
the EPSG:25830/-9999/float32 raster contract and the D-0032 vertical-reference
sidecar.
"""

from __future__ import annotations

import contextlib
import hashlib
import io
import json
from pathlib import Path

import pytest

laspy = pytest.importorskip(
    "laspy", reason="pnoa_preprocessor dtm tests require laspy (pnoa_run env)"
)
scipy = pytest.importorskip(  # noqa: F841 - imported for a clear skip reason
    "scipy", reason="pnoa_preprocessor dtm interpolation requires scipy (pnoa_run env)"
)
rasterio = pytest.importorskip(  # noqa: F841
    "rasterio", reason="pnoa_preprocessor dtm output requires rasterio (pnoa_run env)"
)

import numpy as np  # noqa: E402
import pyproj  # noqa: E402

from pnoa_preprocessor import dtm  # noqa: E402

_EPSG = 25830
_EXTENT = 10.0  # metres; every fixture spans exactly 0..10 in x and y (100 m^2)


def _write_tile(folder, name, *, x, y, z, classification, crs_epsg=_EPSG):
    """Write a tiny point-format-3 tile; prefer LAZ, fall back to LAS."""
    folder.mkdir(parents=True, exist_ok=True)
    header = laspy.LasHeader(point_format=3, version="1.2")
    header.scales = np.array([0.01, 0.01, 0.01])
    header.offsets = np.zeros(3, dtype=float)
    if crs_epsg is not None:
        header.add_crs(pyproj.CRS.from_epsg(crs_epsg))

    las = laspy.LasData(header)
    las.x = np.asarray(x, dtype=float)
    las.y = np.asarray(y, dtype=float)
    las.z = np.asarray(z, dtype=float)
    las.classification = np.asarray(classification, dtype=np.uint8)
    las.return_number = np.ones(len(las.x), dtype=np.uint8)
    las.intensity = np.full(len(las.x), 200, dtype=np.uint16)
    las.update_header()

    try:
        path = folder / f"{name}.laz"
        las.write(path)
        return path
    except Exception:  # no LAZ backend (lazrs) in this environment
        path = folder / f"{name}.las"
        las.write(path)
        return path


def _ground_grid(n, *, z=None):
    """Return x, y, z for an ``n x n`` grid spanning the 10 x 10 m footprint."""
    coords = np.linspace(0.0, _EXTENT, n)
    grid_x, grid_y = np.meshgrid(coords, coords)
    x = grid_x.ravel()
    y = grid_y.ravel()
    if z is None:
        z = np.full(x.size, 10.0)
    return x, y, z


def _dense_ground(folder, name, n=20):
    """400 class-2 points over 100 m^2 => exactly 4 ground pts/m^2."""
    x, y, z = _ground_grid(n)
    path = _write_tile(
        folder, name, x=x, y=y, z=z, classification=np.full(x.size, 2)
    )
    return path, x, y, z


# ---------------------------------------------------------------------------
# 1. Resolution rule: 0.5 m only when every tile has >= 4 ground pts/m^2
# ---------------------------------------------------------------------------


def test_choose_resolution_dense_tile_supports_half_metre(tmp_path):
    path, *_ = _dense_ground(tmp_path / "raw" / "laz", "dense")

    chosen, decisions = dtm.choose_resolution([path])

    assert chosen == pytest.approx(0.5)
    assert chosen == decisions["chosen_resolution_m"]
    assert decisions["target_resolution_m"] == pytest.approx(0.5)
    assert decisions["fallback_resolution_m"] == pytest.approx(1.0)
    # 0.5 m cell => 0.25 m^2 => 1 point/cell == 4 points/m^2.
    assert decisions["required_density_per_m2"] == pytest.approx(4.0)
    assert decisions["all_tiles_support_target"] is True
    assert decisions["limiting_tiles"] == []

    tile = decisions["tiles"][0]
    assert tile["file"] == path.name
    assert tile["ground_point_count"] == 400
    assert tile["tile_area_m2"] == pytest.approx(100.0)
    assert tile["ground_density_per_m2"] == pytest.approx(4.0)
    assert tile["required_density_per_m2"] == pytest.approx(4.0)
    assert tile["supports_target_resolution"] is True
    assert tile["supported_resolution_m"] == pytest.approx(0.5)
    assert "ground density" in tile["reason"]


@pytest.mark.parametrize(
    "n_points, expected_density",
    [
        (399, 3.99),  # one point below the 4 pts/m^2 boundary
        (100, 1.0),
    ],
)
def test_choose_resolution_below_density_falls_back(tmp_path, n_points, expected_density):
    if n_points == 399:
        x, y, z = _ground_grid(20)
        keep = np.ones(x.size, dtype=bool)
        keep[0] = False  # drop an interior/corner point, bounds stay 0..10
        x, y, z = x[keep], y[keep], z[keep]
    else:
        x, y, z = _ground_grid(10)
    assert x.size == n_points
    path = _write_tile(
        tmp_path / "raw" / "laz", "sparse", x=x, y=y, z=z,
        classification=np.full(x.size, 2),
    )

    chosen, decisions = dtm.choose_resolution([path])

    # No upsampling: a tile that cannot support 0.5 m never yields 0.5 m.
    assert chosen == pytest.approx(1.0)
    assert chosen != pytest.approx(0.5)
    assert decisions["all_tiles_support_target"] is False
    assert decisions["limiting_tiles"] == [path.name]

    tile = decisions["tiles"][0]
    assert tile["ground_density_per_m2"] == pytest.approx(expected_density)
    assert tile["supports_target_resolution"] is False
    assert tile["supported_resolution_m"] == pytest.approx(1.0)
    assert "< required" in tile["reason"]
    assert "fallback" in decisions["reason"]


def test_choose_resolution_mixed_tiles_use_conservative_fallback(tmp_path):
    folder = tmp_path / "raw" / "laz"
    dense, *_ = _dense_ground(folder, "dense")
    sx, sy, sz = _ground_grid(10)  # 100 points => 1 pt/m^2
    sparse = _write_tile(
        folder, "sparse", x=sx, y=sy, z=sz,
        classification=np.full(sx.size, 2),
    )

    chosen, decisions = dtm.choose_resolution([dense, sparse])

    assert chosen == pytest.approx(1.0)
    assert decisions["all_tiles_support_target"] is False
    assert decisions["limiting_tiles"] == [sparse.name]
    by_file = {tile["file"]: tile for tile in decisions["tiles"]}
    assert by_file[dense.name]["supports_target_resolution"] is True
    assert by_file[sparse.name]["supports_target_resolution"] is False


# ---------------------------------------------------------------------------
# 5. No-upsample guard: a request finer than the supported resolution errors
# ---------------------------------------------------------------------------


def test_run_refuses_to_upsample(tmp_path):
    sx, sy, sz = _ground_grid(10)  # 1 pt/m^2 => supports only 1.0 m
    tile = _write_tile(
        tmp_path / "raw" / "laz", "sparse", x=sx, y=sy, z=sz,
        classification=np.full(sx.size, 2),
    )
    out = tmp_path / "processed" / "terrain" / "dtm.tif"

    err = io.StringIO()
    with contextlib.redirect_stderr(err):
        rc = dtm.run(
            root=tmp_path,
            config={},
            argv=[str(tile), "--resolution", "0.5", "--out", str(out)],
        )

    assert rc == 2
    assert "refusing to upsample" in err.getvalue()
    assert "finer than the supported" in err.getvalue()
    assert not out.exists()


# ---------------------------------------------------------------------------
# 2. generate_dtm: class-2 only, GeoTIFF contract, vertical-reference metadata
# ---------------------------------------------------------------------------


def test_generate_dtm_uses_only_ground_points(tmp_path):
    folder = tmp_path / "raw" / "laz"
    x, y, _ = _ground_grid(20)
    z_ground = np.full(x.size, 10.0)
    # Building returns sit on the same (x, y) at a very different height: if
    # they leaked into the DTM the surface would jump towards 50 m.
    z_building = np.full(x.size, 50.0)
    path = _write_tile(
        folder,
        "mixed",
        x=np.concatenate([x, x]),
        y=np.concatenate([y, y]),
        z=np.concatenate([z_ground, z_building]),
        classification=np.concatenate(
            [np.full(x.size, 2), np.full(x.size, 6)]
        ),
    )
    out = tmp_path / "processed" / "terrain" / "dtm.tif"

    meta = dtm.generate_dtm([path], out, resolution=0.5, method="idw")

    assert out.is_file()
    with rasterio.open(out) as ds:
        assert ds.dtypes[0] == "float32"
        assert ds.count == 1
        assert ds.nodata == pytest.approx(-9999.0)
        assert ds.crs is not None
        assert ds.crs.to_epsg() == _EPSG
        assert ds.res[0] == pytest.approx(0.5)
        assert ds.res[1] == pytest.approx(0.5)
        assert ds.transform.a == pytest.approx(0.5)
        data = ds.read(1)

    valid = data != np.float32(-9999.0)
    assert valid.any()
    # Class 6 was excluded, so every cell is the flat class-2 ground at 10 m.
    assert np.allclose(data[valid], 10.0, atol=1e-4)

    # Metadata records the filtering and the D-0032 vertical block.
    assert meta["source"]["ground_class_codes"] == [2]
    assert meta["source"]["reclassification"] == "none"
    assert meta["resolution_m"] == pytest.approx(0.5)
    assert meta["dtype"] == "float32"
    assert meta["nodata"] == pytest.approx(-9999.0)
    assert meta["crs"]["horizontal"] == "EPSG:25830"

    vertical = meta["vertical_reference"]
    assert vertical["status"] == "verified"
    assert vertical["method"] == "spec-established"
    assert vertical["transformation"] is None
    assert vertical["z_values_preserved"] is True
    assert vertical["source_decision"] == "D-0032"
    caveats = " ".join(vertical["caveats"]).lower()
    assert "t-15" in caveats
    assert "geoid" in caveats
    assert "transform" in caveats


def test_run_writes_sidecar_with_decision_and_vertical_reference(tmp_path):
    path, *_ = _dense_ground(tmp_path / "raw" / "laz", "dense")
    out = tmp_path / "processed" / "terrain" / "dtm.tif"
    sidecar = Path(str(out) + ".json")

    stdout, stderr = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
        rc = dtm.run(
            root=tmp_path,
            config={},
            argv=[
                str(path),
                "--out", str(out),
                "--resolution", "0.5",
                "--compare-methods",
            ],
        )

    assert rc == 0, stderr.getvalue()
    assert stderr.getvalue() == ""
    assert out.is_file()
    assert sidecar.is_file()

    doc = json.loads(sidecar.read_text(encoding="utf-8"))
    assert doc["command"] == "dtm"
    assert doc["crs"]["horizontal"] == "EPSG:25830"
    assert doc["source"]["ground_class_codes"] == [2]

    decisions = doc["resolution_decisions"]
    assert "no upsampling" in decisions["rule"]
    assert decisions["chosen_resolution_m"] == pytest.approx(0.5)
    assert decisions["required_density_per_m2"] == pytest.approx(4.0)
    assert decisions["all_tiles_support_target"] is True
    assert decisions["tiles"][0]["ground_density_per_m2"] == pytest.approx(4.0)

    vertical = doc["vertical_reference"]
    assert vertical["status"] == "verified"
    assert vertical["method"] == "spec-established"
    assert vertical["transformation"] is None
    assert vertical["z_values_preserved"] is True
    assert vertical["source_decision"] == "D-0032"
    caveats = " ".join(vertical["caveats"]).lower()
    assert "t-15" in caveats and "geoid" in caveats and "transform" in caveats

    # The measured comparison is also persisted in the sidecar.
    comparison = doc["comparison"]
    assert comparison is not None
    assert comparison["recommendation"] in {"idw", "linear"}
    for method in ("idw", "linear"):
        stats = comparison[method]
        assert stats["sample_n"] > 0
        for key in ("rmse", "mae", "bias", "max_abs_err"):
            assert stats[key] is not None

    with rasterio.open(out) as ds:
        assert ds.dtypes[0] == "float32"
        assert ds.nodata == pytest.approx(-9999.0)
        assert ds.crs.to_epsg() == _EPSG


# ---------------------------------------------------------------------------
# 3. Windowed processing with an edge margin produces the same surface
# ---------------------------------------------------------------------------


def test_windowed_generation_matches_default_windowing(tmp_path):
    path, *_ = _dense_ground(tmp_path / "raw" / "laz", "dense")
    out_default = tmp_path / "out" / "dtm_default.tif"
    out_small = tmp_path / "out" / "dtm_small.tif"

    meta_default = dtm.generate_dtm(
        [path], out_default, resolution=0.5, window_cells=512, margin_cells=32
    )
    meta_small = dtm.generate_dtm(
        [path], out_small, resolution=0.5, window_cells=4, margin_cells=1
    )

    # 20 x 20 cells at 0.5 m: one default window vs a 5 x 5 grid of windows.
    assert meta_default["counts"]["windows"] == 1
    assert meta_small["counts"]["windows"] == 25
    assert meta_small["interpolation"]["window_cells"] == 4
    assert meta_small["interpolation"]["margin_cells"] == 1

    with rasterio.open(out_default) as ds:
        default = ds.read(1)
        default_crs = ds.crs.to_epsg()
        default_res = ds.res
    with rasterio.open(out_small) as ds:
        small = ds.read(1)
        assert ds.crs.to_epsg() == default_crs
        assert ds.res == pytest.approx(default_res)

    assert small.shape == default.shape
    default_valid = default != np.float32(-9999.0)
    small_valid = small != np.float32(-9999.0)
    assert np.array_equal(default_valid, small_valid)
    # Flat class-2 plane: IDW is exact, so windowing must not change values.
    assert np.allclose(default[default_valid], small[small_valid], atol=1e-4)
    assert meta_small["counts"]["cells_valid"] == meta_default["counts"]["cells_valid"]


# ---------------------------------------------------------------------------
# 4. Measured IDW vs TIN/linear comparison on a synthetic sloped plane
# ---------------------------------------------------------------------------


def test_compare_methods_measures_idw_and_linear_on_slope():
    x, y, _ = _ground_grid(20)
    # Known sloped plane: z = 0.1 x + 0.2 y + 5 (metres).
    z = 0.1 * x + 0.2 * y + 5.0

    result = dtm._compare_methods(x, y, z)

    assert result["status"] == "ok"
    assert result["train_n"] > 0
    assert result["test_n"] > 0
    assert result["sample_n"] == x.size

    for method in ("idw", "linear"):
        stats = result[method]
        assert stats["sample_n"] > 0
        for key in ("rmse", "mae", "bias", "max_abs_err"):
            assert stats[key] is not None
        # ``bias`` is signed; the error magnitudes cannot be negative.
        for key in ("rmse", "mae", "max_abs_err"):
            assert float(stats[key]) >= 0.0

    assert result["recommendation"] in {"idw", "linear"}
    # On an exact plane both interpolators reproduce the surface; this fails if
    # the comparison returns placeholders instead of real measurements.
    assert result["linear"]["rmse"] < 1e-4
    assert result["idw"]["rmse"] < 0.5


# ---------------------------------------------------------------------------
# Failure state: a missing tile CRS is rejected, never guessed
# ---------------------------------------------------------------------------


def test_run_rejects_missing_tile_crs(tmp_path):
    x, y, z = _ground_grid(20)
    tile = _write_tile(
        tmp_path / "raw" / "laz", "no_crs", x=x, y=y, z=z,
        classification=np.full(x.size, 2), crs_epsg=None,
    )
    out = tmp_path / "processed" / "terrain" / "dtm.tif"

    err = io.StringIO()
    with contextlib.redirect_stderr(err):
        rc = dtm.run(root=tmp_path, config={}, argv=[str(tile), "--out", str(out)])

    assert rc == 2
    assert "CRS missing/UNCONFIRMED" in err.getvalue()
    assert not out.exists()


# ---------------------------------------------------------------------------
# Failure state: inconsistent or non-25830 tile CRS is rejected, never guessed
# ---------------------------------------------------------------------------


def test_rejects_inconsistent_tile_crs(tmp_path):
    folder = tmp_path / "raw" / "laz"
    x, y, z = _ground_grid(20)
    ground = np.full(x.size, 2)
    tile_25830 = _write_tile(
        folder, "a_25830", x=x, y=y, z=z, classification=ground, crs_epsg=25830
    )
    # Same footprint, different declared CRS: the headers disagree.
    tile_25831 = _write_tile(
        folder, "b_25831", x=x, y=y, z=z, classification=ground, crs_epsg=25831
    )
    out = tmp_path / "processed" / "terrain" / "dtm.tif"

    with pytest.raises(ValueError, match="inconsistent"):
        dtm.generate_dtm([tile_25830, tile_25831], out, resolution=0.5)

    err = io.StringIO()
    with contextlib.redirect_stderr(err):
        rc = dtm.run(
            root=tmp_path,
            config={},
            argv=[str(tile_25830), str(tile_25831), "--out", str(out)],
        )

    assert rc == 2
    assert "inconsistent" in err.getvalue()
    assert not out.exists()


def test_rejects_non_25830_tile_crs(tmp_path):
    x, y, z = _ground_grid(20)
    tile = _write_tile(
        tmp_path / "raw" / "laz", "utm31", x=x, y=y, z=z,
        classification=np.full(x.size, 2), crs_epsg=25831,
    )
    out = tmp_path / "processed" / "terrain" / "dtm.tif"

    with pytest.raises(ValueError, match="25830"):
        dtm.generate_dtm([tile], out, resolution=0.5)

    err = io.StringIO()
    with contextlib.redirect_stderr(err):
        rc = dtm.run(root=tmp_path, config={}, argv=[str(tile), "--out", str(out)])

    assert rc == 2
    assert "25830" in err.getvalue()
    assert not out.exists()


# ---------------------------------------------------------------------------
# 6. Parallel window generation (T-25): jobs > 1 must not change the result
# ---------------------------------------------------------------------------
#
# The sequential-vs-parallel comparison uses a sloped plane at the same
# density as ``_dense_ground`` (20 x 20 points, 4 ground pts/m^2): on the flat
# 10 m plane a window written at the wrong offset would still read as 10 m,
# so it could not fail.  On the slope, a misplaced, dropped or duplicated
# window changes the array.  Determinism and CLI tests use ``_dense_ground``.


def _dense_ground_slope(folder, name, n=20):
    """400 class-2 points on z = 0.1 x + 0.2 y + 5 over the 10 x 10 m footprint."""
    x, y, _ = _ground_grid(n)
    z = 0.1 * x + 0.2 * y + 5.0
    return _write_tile(
        folder, name, x=x, y=y, z=z, classification=np.full(x.size, 2)
    )


def _read_dtm_array(path):
    with rasterio.open(path) as ds:
        return ds.read(1)


def test_parallel_window_generation_matches_sequential(tmp_path):
    path = _dense_ground_slope(tmp_path / "raw" / "laz", "dense_slope")
    out_sequential = tmp_path / "out" / "sequential" / "dtm.tif"
    out_parallel = tmp_path / "out" / "parallel" / "dtm.tif"

    # 1.0 m cells over 10 m => a 10 x 10 raster; window_cells=5 => 2 x 2 windows.
    meta_sequential = dtm.generate_dtm(
        [path], out_sequential, resolution=1.0,
        window_cells=5, margin_cells=1, jobs=1,
    )
    meta_parallel = dtm.generate_dtm(
        [path], out_parallel, resolution=1.0,
        window_cells=5, margin_cells=1, jobs=4,
    )

    assert meta_sequential["counts"]["windows"] == 4
    assert meta_parallel["counts"]["windows"] == 4
    assert meta_parallel["counts"]["cells_valid"] == (
        meta_sequential["counts"]["cells_valid"]
    )

    sequential = _read_dtm_array(out_sequential)
    parallel = _read_dtm_array(out_parallel)
    assert parallel.shape == sequential.shape

    nodata = np.float32(-9999.0)
    assert np.array_equal(parallel != nodata, sequential != nodata)
    assert np.array_equal(parallel, sequential)


def test_parallel_generation_is_deterministic(tmp_path):
    path, *_ = _dense_ground(tmp_path / "raw" / "laz", "dense")
    # Same basename in both directories so the sidecar-name raster tag matches.
    out_first = tmp_path / "run1" / "dtm.tif"
    out_second = tmp_path / "run2" / "dtm.tif"

    # 0.5 m cells over 10 m => 20 x 20 cells; window_cells=4 => 25 windows.
    meta_first = dtm.generate_dtm(
        [path], out_first, resolution=0.5,
        window_cells=4, margin_cells=1, jobs=4,
    )
    meta_second = dtm.generate_dtm(
        [path], out_second, resolution=0.5,
        window_cells=4, margin_cells=1, jobs=4,
    )

    assert meta_first["counts"]["windows"] == 25
    assert meta_second["counts"]["windows"] == meta_first["counts"]["windows"]
    assert meta_second["counts"]["cells_valid"] == (
        meta_first["counts"]["cells_valid"]
    )

    first = _read_dtm_array(out_first)
    second = _read_dtm_array(out_second)
    assert second.shape == first.shape

    nodata = np.float32(-9999.0)
    assert np.array_equal(second != nodata, first != nodata)
    assert np.array_equal(second, first)

    # T-25 determinism is byte-level: reruns must hash identically.
    assert hashlib.sha256(out_second.read_bytes()).hexdigest() == (
        hashlib.sha256(out_first.read_bytes()).hexdigest()
    )


@pytest.mark.parametrize("jobs", ["2", "0", "-1"])
def test_run_jobs_cli_parsing_resolves_and_writes(tmp_path, jobs):
    # --jobs 2 exercises the parallel path through the CLI.  --jobs 0 / -1 must
    # resolve (to the CPU count in generate_dtm), not crash the thread pool.
    path, *_ = _dense_ground(tmp_path / "raw" / "laz", "dense")
    out = tmp_path / "processed" / "terrain" / "dtm.tif"

    stdout, stderr = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
        rc = dtm.run(
            root=tmp_path,
            config={},
            argv=[
                str(path),
                "--out", str(out),
                "--resolution", "0.5",
                "--window-cells", "5",
                "--margin-cells", "1",
                "--jobs", jobs,
            ],
        )

    assert rc == 0, stderr.getvalue()
    assert stderr.getvalue() == ""
    assert out.is_file()
    assert Path(str(out) + ".json").is_file()

    data = _read_dtm_array(out)
    valid = data != np.float32(-9999.0)
    assert valid.any()
    # Flat class-2 ground at 10 m, whatever the resolved worker count was.
    assert np.allclose(data[valid], 10.0, atol=1e-4)


# ---------------------------------------------------------------------------
# 7. Atomic output (T-25): a failed run never leaves a truncated dtm.tif and
#    never destroys the previous good raster.
# ---------------------------------------------------------------------------


def test_failed_run_keeps_previous_raster_and_leaves_no_partial(tmp_path, monkeypatch):
    path = _dense_ground_slope(tmp_path / "raw" / "laz", "dense_slope")
    out = tmp_path / "processed" / "terrain" / "dtm.tif"

    dtm.generate_dtm([path], out, resolution=1.0, window_cells=5, margin_cells=1)
    good = out.read_bytes()

    calls = {"n": 0}
    real = dtm._process_one_window

    def flaky(**kwargs):
        calls["n"] += 1
        if calls["n"] == 3:
            raise RuntimeError("simulated crash mid-run")
        return real(**kwargs)

    monkeypatch.setattr(dtm, "_process_one_window", flaky)
    with pytest.raises(RuntimeError, match="simulated crash"):
        dtm.generate_dtm([path], out, resolution=1.0, window_cells=5, margin_cells=1)

    assert out.read_bytes() == good
    assert not out.with_name(out.name + ".partial").exists()


def test_parallel_records_jobs_in_metadata(tmp_path):
    path = _dense_ground_slope(tmp_path / "raw" / "laz", "dense_slope")
    out = tmp_path / "out" / "dtm.tif"
    meta = dtm.generate_dtm(
        [path], out, resolution=1.0, window_cells=5, margin_cells=1, jobs=2
    )
    assert meta["interpolation"]["jobs"] == 2
    assert meta["interpolation"]["parallelism"] == "processes (spawn)"

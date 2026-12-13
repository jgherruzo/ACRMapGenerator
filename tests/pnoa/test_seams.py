"""Tests for ``pnoa_preprocessor.seams`` (SPEC 14, 15; T-15b).

Synthetic GeoTIFF DTMs only, written under pytest's ``tmp_path``; no
network and no real PNOA data.  A 1024x64 DTM whose lower half is 10 m
above its upper half jumps at the default 512-cell row boundary and must
yield verdict ``"seam detected"``; a uniform DTM must yield ``"no seam"``.
"""

from __future__ import annotations

import contextlib
import io
import json
from pathlib import Path

import pytest

rasterio = pytest.importorskip(
    "rasterio", reason="pnoa_preprocessor seams tests require rasterio (pnoa_run env)"
)

import numpy as np  # noqa: E402

pnoa_preprocessor = pytest.importorskip("pnoa_preprocessor", reason="pnoa_preprocessor seams tests require pnoa_preprocessor (pnoa_run env)")
from pnoa_preprocessor import seams  # noqa: E402

_EPSG = 25830
_NODATA = -9999.0
_HEIGHT = 1024
_WIDTH = 64


def _run(root, argv=(), config=None):
    """Call seams.run and return (exit_code, stdout_text, stderr_text)."""
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        rc = seams.run(
            root=root, config={} if config is None else config, argv=list(argv)
        )
    return rc, out.getvalue(), err.getvalue()


def _write_raster(path, data, pixel_size_m=10.0):
    """Write a float32 EPSG:25830 GeoTIFF at the given resolution (default 10 m)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    arr = np.asarray(data, dtype=np.float32)
    height, width = arr.shape
    profile = {
        "driver": "GTiff",
        "dtype": "float32",
        "nodata": _NODATA,
        "width": width,
        "height": height,
        "count": 1,
        "crs": f"EPSG:{_EPSG}",
        "transform": rasterio.transform.from_origin(
            0.0, float(height * pixel_size_m), pixel_size_m, pixel_size_m
        ),
    }
    with rasterio.open(path, "w", **profile) as ds:
        ds.write(arr, 1)
    return path


# ---------------------------------------------------------------------------
# A 10 m jump at the 512-cell row boundary is a seam.
# ---------------------------------------------------------------------------


def test_seam_detected(tmp_path):
    data = np.zeros((_HEIGHT, _WIDTH), dtype=np.float32)
    data[512:, :] = 10.0
    dtm_path = _write_raster(tmp_path / "processed" / "terrain" / "dtm.tif", data)
    out_path = tmp_path / "processed" / "metadata" / "seam_report.json"

    rc, out, err = _run(
        tmp_path,
        argv=("--dtm", str(dtm_path), "--out", str(out_path)),
    )
    assert rc == 0, err
    assert err == ""
    report = json.loads(out)

    assert report["format"] == "pnoa_seams_v1"
    assert report["command"] == "seams"
    assert Path(report["dtm"]) == dtm_path
    assert out_path.is_file()
    assert json.loads(out_path.read_text(encoding="utf-8")) == report

    assert report["verdict"] == "seam detected"
    jumps = {jump["index"]: jump for jump in report["row_boundary_jumps"]}
    assert 512 in jumps
    assert jumps[512]["max_abs_jump"] >= 9
    assert jumps[512]["mean_abs_jump"] == pytest.approx(10.0)
    assert report["summary"]["max_row_jump"] >= 9


# ---------------------------------------------------------------------------
# A 10 m jump at the 1000-cell tile boundary (1 m pixels, default
# --tile-size-m 1000) is a tile seam, even though it is not on the default
# 512-cell window boundary.
# ---------------------------------------------------------------------------


def test_tile_boundary_seam_at_1000_cells(tmp_path):
    data = np.zeros((2048, _WIDTH), dtype=np.float32)
    data[1000:, :] = 10.0
    dtm_path = _write_raster(
        tmp_path / "processed" / "terrain" / "dtm.tif", data, pixel_size_m=1.0
    )
    out_path = tmp_path / "processed" / "metadata" / "seam_report.json"

    rc, out, err = _run(
        tmp_path,
        argv=("--dtm", str(dtm_path), "--out", str(out_path)),
    )
    assert rc == 0, err
    assert err == ""
    report = json.loads(out)

    assert report["tile_size_cells"] == 1000
    assert report["verdict"] == "seam detected"
    jumps = {jump["index"]: jump for jump in report["tile_row_jumps"]}
    assert 1000 in jumps
    assert jumps[1000]["max_abs_jump"] >= 9
    assert jumps[1000]["mean_abs_jump"] == pytest.approx(10.0)
    assert report["summary"]["max_tile_row_jump"] >= 9
    # The jump sits on a tile boundary, not a default 512-cell window boundary.
    window_indexes = {jump["index"] for jump in report["row_boundary_jumps"]}
    assert 1000 not in window_indexes


# ---------------------------------------------------------------------------
# A uniform DTM has no seam.
# ---------------------------------------------------------------------------


def test_no_seam(tmp_path):
    data = np.zeros((_HEIGHT, _WIDTH), dtype=np.float32)
    dtm_path = _write_raster(tmp_path / "processed" / "terrain" / "dtm.tif", data)
    out_path = tmp_path / "processed" / "metadata" / "seam_report.json"

    rc, out, err = _run(
        tmp_path,
        argv=("--dtm", str(dtm_path), "--out", str(out_path)),
    )
    assert rc == 0, err
    assert err == ""
    report = json.loads(out)

    assert report["verdict"] == "no seam"
    assert report["summary"]["max_row_jump"] == pytest.approx(0.0)
    assert report["summary"]["max_col_jump"] == pytest.approx(0.0)
    for jump in report["row_boundary_jumps"] + report["col_boundary_jumps"]:
        assert jump["max_abs_jump"] == pytest.approx(0.0)

"""Tests for ``pnoa_preprocessor.compare`` (SPEC 14, 15; T-23).

Synthetic GeoTIFF rasters only, written under pytest's ``tmp_path``; no
network and no real PNOA/Copernicus data.  ``compare`` reads rasters only, so
no LAS/LAZ fixture (and no laspy) is needed here.  Two aligned EPSG:25830
rasters whose known difference is exactly +2 m must yield rc 0 and a
``pnoa_compare_v1`` report carrying per-raster stats, difference stats,
``sample_point_diffs`` and ``copernicus_offset_at_corridor_edge``; a missing
reference raster is rc 2 and writes no report.
"""

from __future__ import annotations

import contextlib
import io
import json
import math
from pathlib import Path

import pytest

rasterio = pytest.importorskip(
    "rasterio", reason="pnoa_preprocessor compare tests require rasterio (pnoa_run env)"
)

import numpy as np  # noqa: E402

pnoa_preprocessor = pytest.importorskip("pnoa_preprocessor", reason="pnoa_preprocessor compare tests require pnoa_preprocessor (pnoa_run env)")
from pnoa_preprocessor import compare  # noqa: E402

_EPSG = 25830
_NODATA = -9999.0
_WIDTH = 8
_HEIGHT = 8
_OFFSET_M = 2.0  # known DTM - reference difference on every pixel


def _run(root, argv=(), config=None):
    """Call compare.run and return (exit_code, stdout_text, stderr_text)."""
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        rc = compare.run(
            root=root, config={} if config is None else config, argv=list(argv)
        )
    return rc, out.getvalue(), err.getvalue()


def _write_raster(path, data):
    """Write a float32 EPSG:25830 GeoTIFF on the shared 8x8 / 10 m grid."""
    path.parent.mkdir(parents=True, exist_ok=True)
    profile = {
        "driver": "GTiff",
        "dtype": "float32",
        "nodata": _NODATA,
        "width": _WIDTH,
        "height": _HEIGHT,
        "count": 1,
        "crs": f"EPSG:{_EPSG}",
        # Same origin/resolution for both rasters: no reprojection shift.
        "transform": rasterio.transform.from_origin(0.0, 80.0, 10.0, 10.0),
    }
    with rasterio.open(path, "w", **profile) as ds:
        ds.write(np.asarray(data, dtype=np.float32), 1)
    return path


def _aligned_pair(folder):
    """Return (dtm, reference) rasters differing by exactly ``_OFFSET_M``."""
    rows, cols = np.mgrid[0:_HEIGHT, 0:_WIDTH]
    reference = 100.0 + cols + 10.0 * rows
    dtm = reference + _OFFSET_M
    dtm_path = _write_raster(folder / "dtm.tif", dtm)
    ref_path = _write_raster(folder / "reference.tif", reference)
    return dtm_path, ref_path


# ---------------------------------------------------------------------------
# Two aligned rasters: rc 0 and a full pnoa_compare_v1 report.
# ---------------------------------------------------------------------------


def test_aligned_rasters_compare_ok(tmp_path):
    dtm_path, ref_path = _aligned_pair(tmp_path / "processed" / "terrain")
    out_path = tmp_path / "processed" / "metadata" / "comparison_report.json"

    rc, out, err = _run(
        tmp_path,
        argv=(
            "--dtm", str(dtm_path),
            "--reference", str(ref_path),
            "--out", str(out_path),
            "--samples", "5",
        ),
    )
    assert rc == 0, err
    assert err == ""
    report = json.loads(out)

    assert report["format"] == "pnoa_compare_v1"
    assert report["command"] == "compare"
    assert Path(report["root"]) == tmp_path
    assert out_path.is_file()
    assert json.loads(out_path.read_text(encoding="utf-8")) == report

    # Per-raster stats for both aligned inputs.
    for key, path in (("dtm", dtm_path), ("reference", ref_path)):
        stats = report[key]
        assert Path(stats["path"]) == path
        assert stats["crs_epsg"] == _EPSG
        assert stats["width"] == _WIDTH
        assert stats["height"] == _HEIGHT
        assert stats["pixel_size_x"] == pytest.approx(10.0)
        assert stats["pixel_size_y"] == pytest.approx(10.0)
        assert stats["nodata"] == pytest.approx(_NODATA)
        assert stats["valid_pixels"] == _WIDTH * _HEIGHT
        assert stats["total_pixels"] == _WIDTH * _HEIGHT
        assert stats["valid_pixel_percent"] == pytest.approx(100.0)
        assert stats["stats"]["count"] == _WIDTH * _HEIGHT

    assert report["dtm"]["stats"]["mean"] == pytest.approx(
        report["reference"]["stats"]["mean"] + _OFFSET_M
    )

    # Difference stats over all overlapping valid pixels: exactly +2 m.
    diff = report["difference"]
    assert report["valid_pixels"] == _WIDTH * _HEIGHT
    assert diff["count"] == _WIDTH * _HEIGHT
    assert diff["mean"] == pytest.approx(_OFFSET_M)
    assert diff["median"] == pytest.approx(_OFFSET_M)
    assert diff["min"] == pytest.approx(_OFFSET_M)
    assert diff["max"] == pytest.approx(_OFFSET_M)
    assert diff["bias"] == pytest.approx(_OFFSET_M)
    assert diff["mae"] == pytest.approx(_OFFSET_M)
    assert diff["rmse"] == pytest.approx(_OFFSET_M)

    # Requested sample size is honoured and every sample shows the offset.
    samples = report["sample_point_diffs"]
    assert report["sample_count"] == 5
    assert len(samples) == 5
    for sample in samples:
        assert {"row", "col", "x", "y", "dtm_m", "reference_m", "diff_m"} <= set(
            sample
        )
        assert sample["diff_m"] == pytest.approx(_OFFSET_M)
        assert sample["dtm_m"] == pytest.approx(
            sample["reference_m"] + _OFFSET_M
        )
        assert 0 <= sample["row"] < _HEIGHT
        assert 0 <= sample["col"] < _WIDTH

    # Without a route the edge offset uses the outer-bounds band; the 10 m
    # pixels over an 80 m raster still leave straddling edge pixels, and the
    # offset there is the same known +2 m.
    edge = report["copernicus_offset_at_corridor_edge"]
    assert edge["sample_count"] > 0
    assert edge["mean_offset_m"] == pytest.approx(_OFFSET_M)
    assert edge["median_offset_m"] == pytest.approx(_OFFSET_M)
    assert edge["min_offset_m"] == pytest.approx(_OFFSET_M)
    assert edge["max_offset_m"] == pytest.approx(_OFFSET_M)
    assert edge["corridor_buffer_m"] == pytest.approx(60.0)
    assert edge["edge_width_m"] == pytest.approx(30.0)


# ---------------------------------------------------------------------------
# Missing reference raster: rc 2, no report.
# ---------------------------------------------------------------------------


def test_missing_reference_exits_2(tmp_path):
    dtm_path, _ = _aligned_pair(tmp_path / "processed" / "terrain")
    missing = tmp_path / "processed" / "terrain" / "missing-reference.tif"
    assert not missing.exists()
    out_path = tmp_path / "processed" / "metadata" / "comparison_report.json"

    rc, out, err = _run(
        tmp_path,
        argv=(
            "--dtm", str(dtm_path),
            "--reference", str(missing),
            "--out", str(out_path),
        ),
    )

    assert rc == 2
    assert out.strip() == ""
    assert "reference" in err.lower()
    assert "not found" in err.lower()
    assert not out_path.exists()


# ---------------------------------------------------------------------------
# Worst points (T-15b): present, sorted by |diff|, finite slope.
# ---------------------------------------------------------------------------


def _write_raster_at(path, data, origin_x, origin_y):
    """Write a float32 EPSG:25830 GeoTIFF with the given top-left origin."""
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
        "transform": rasterio.transform.from_origin(origin_x, origin_y, 10.0, 10.0),
    }
    with rasterio.open(path, "w", **profile) as ds:
        ds.write(arr, 1)
    return path


def test_worst_points_present_sorted_slope_finite(tmp_path):
    rows, cols = np.mgrid[0:_HEIGHT, 0:_WIDTH]
    reference = 100.0 + cols + 10.0 * rows
    dtm = reference + _OFFSET_M
    # One interior cell deviates by +100 m instead of the usual +2 m.
    dtm[3, 4] = reference[3, 4] + 100.0
    folder = tmp_path / "processed" / "terrain"
    dtm_path = _write_raster(folder / "dtm.tif", dtm)
    ref_path = _write_raster(folder / "reference.tif", reference)
    out_path = tmp_path / "processed" / "metadata" / "comparison_report.json"

    rc, out, err = _run(
        tmp_path,
        argv=(
            "--dtm", str(dtm_path),
            "--reference", str(ref_path),
            "--out", str(out_path),
            "--samples", "5",
            "--worst", "5",
        ),
    )
    assert rc == 0, err
    assert err == ""
    report = json.loads(out)

    worst = report["worst_points"]
    assert isinstance(worst, list)
    assert 1 <= len(worst) <= 5

    abs_diffs = [abs(point["diff_m"]) for point in worst]
    assert abs_diffs == sorted(abs_diffs, reverse=True)

    for point in worst:
        assert {"x", "y", "dtm_m", "reference_m", "diff_m", "slope_m_per_m"} <= set(
            point
        )
        assert math.isfinite(point["slope_m_per_m"])
        assert point["dtm_m"] == pytest.approx(
            point["reference_m"] + point["diff_m"]
        )

    # The planted +100 m outlier dominates the worst-points list.
    assert worst[0]["diff_m"] == pytest.approx(100.0)


def test_worst_zero_omits_points(tmp_path):
    """Without --worst (default 0) no worst points are returned."""
    dtm_path, ref_path = _aligned_pair(tmp_path / "processed" / "terrain")
    out_path = tmp_path / "processed" / "metadata" / "comparison_report.json"

    rc, out, err = _run(
        tmp_path,
        argv=(
            "--dtm", str(dtm_path),
            "--reference", str(ref_path),
            "--out", str(out_path),
            "--samples", "5",
        ),
    )
    assert rc == 0, err
    assert err == ""
    report = json.loads(out)

    assert report["worst_points"] == []
    assert report["worst_points_returned"] == 0
    assert report["worst_points_requested"] == 0


def test_worst_negative_exits_2(tmp_path):
    dtm_path, ref_path = _aligned_pair(tmp_path / "processed" / "terrain")
    out_path = tmp_path / "processed" / "metadata" / "comparison_report.json"

    rc, out, err = _run(
        tmp_path,
        argv=(
            "--dtm", str(dtm_path),
            "--reference", str(ref_path),
            "--out", str(out_path),
            "--worst", "-1",
        ),
    )

    assert rc == 2
    assert out.strip() == ""
    assert "worst" in err.lower()
    assert not out_path.exists()


def test_multiple_references_mosaic(tmp_path):
    rows, cols = np.mgrid[0:_HEIGHT, 0:_WIDTH]
    reference = 100.0 + cols + 10.0 * rows
    dtm = reference + _OFFSET_M
    folder = tmp_path / "processed" / "terrain"
    dtm_path = _write_raster(folder / "dtm.tif", dtm)
    # Two reference tiles covering the left and right halves.
    left_path = _write_raster_at(
        folder / "reference_left.tif", reference[:, :4], 0.0, 80.0
    )
    right_path = _write_raster_at(
        folder / "reference_right.tif", reference[:, 4:], 40.0, 80.0
    )
    out_path = tmp_path / "processed" / "metadata" / "comparison_report.json"

    rc, out, err = _run(
        tmp_path,
        argv=(
            "--dtm", str(dtm_path),
            "--reference", str(left_path), str(right_path),
            "--out", str(out_path),
            "--samples", "5",
            "--worst", "5",
        ),
    )
    assert rc == 0, err
    assert err == ""
    report = json.loads(out)

    assert isinstance(report["reference"], list)
    assert len(report["reference"]) == 2
    assert report["valid_pixels"] == _WIDTH * _HEIGHT
    assert report["difference"]["mean"] == pytest.approx(_OFFSET_M)
    assert report["difference"]["min"] == pytest.approx(_OFFSET_M)
    assert report["difference"]["max"] == pytest.approx(_OFFSET_M)
    worst = report["worst_points"]
    assert isinstance(worst, list)
    assert 1 <= len(worst) <= 5
    for point in worst:
        assert point["diff_m"] == pytest.approx(_OFFSET_M)

"""Tests for ``pnoa_preprocessor.inspect`` (SPEC 9.1).

Synthetic LAS/LAZ tiles only, written under pytest's ``tmp_path``; no network
and no real PNOA data.  The JSON keys and literal values asserted here are the
ones ``inspect._inspect_tile`` / ``inspect._aggregate`` actually emit, including
the ``UNCONFIRMED`` missing-CRS literal (never an inferred EPSG code).
"""

from __future__ import annotations

import json
from datetime import date

import pytest

laspy = pytest.importorskip(
    "laspy", reason="pnoa_preprocessor inspect tests require laspy (pnoa_run env)"
)

import numpy as np  # noqa: E402
import pyproj  # noqa: E402

from pnoa_preprocessor import inspect  # noqa: E402

_EPSG = 25830
_CLASSIFICATION = [2, 2, 3, 6]  # ground, ground, vegetation, building
_RETURN_NUMBER = [1, 1, 2, 1]
_INTENSITY = [100, 200, 300, 400]
_X = [0.0, 10.0, 5.0, 2.0]
_Y = [0.0, 0.0, 10.0, 6.0]
_Z = [10.0, 10.0, 12.0, 11.0]


def _write_tile(
    folder,
    name,
    *,
    x=_X,
    y=_Y,
    z=_Z,
    classification=_CLASSIFICATION,
    return_number=_RETURN_NUMBER,
    intensity=_INTENSITY,
    gps_time=None,
    creation_date=None,
    offsets=(0.0, 0.0, 0.0),
    crs_epsg=_EPSG,
):
    """Write a tiny point-format-3 tile; prefer LAZ, fall back to LAS."""
    folder.mkdir(parents=True, exist_ok=True)
    header = laspy.LasHeader(point_format=3, version="1.2")
    header.scales = np.array([0.01, 0.01, 0.01])
    header.offsets = np.array(offsets, dtype=float)
    if creation_date is not None:
        header.creation_date = creation_date
    if crs_epsg is not None:
        header.add_crs(pyproj.CRS.from_epsg(crs_epsg))

    las = laspy.LasData(header)
    las.x = np.asarray(x, dtype=float)
    las.y = np.asarray(y, dtype=float)
    las.z = np.asarray(z, dtype=float)
    las.classification = np.asarray(classification, dtype=np.uint8)
    las.return_number = np.asarray(return_number, dtype=np.uint8)
    las.intensity = np.asarray(intensity, dtype=np.uint16)
    if gps_time is not None:
        las.gps_time = np.asarray(gps_time, dtype=float)
    las.update_header()

    try:
        path = folder / f"{name}.laz"
        las.write(path)
        return path
    except Exception:  # no LAZ backend (lazrs) in this environment
        path = folder / f"{name}.las"
        las.write(path)
        return path


def _run(root, argv=()):
    """Call inspect.run with argv and return (exit_code, stdout_text, stderr_text)."""
    import contextlib
    import io

    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        rc = inspect.run(root=root, config={}, argv=list(argv))
    return rc, out.getvalue(), err.getvalue()


def test_single_tile_report(tmp_path):
    gps_time = [10.5, 20.25, 30.75, 40.0]
    path = _write_tile(
        tmp_path / "raw" / "laz",
        "tile",
        gps_time=gps_time,
        creation_date=date(2021, 6, 15),
    )

    rc, out, err = _run(tmp_path)
    assert rc == 0, err
    report = json.loads(out)

    assert report["file_count"] == 1
    assert report["total_points"] == 4
    assert report["errors"] == []

    tile = report["tiles"][0]
    assert tile["file"] == path.name
    assert tile["relative_path"] == str(path.relative_to(tmp_path))
    assert tile["point_count"] == 4

    # CRS decoded from the header value the fixture wrote (never guessed).
    assert tile["crs_source"] == "header"
    assert "25830" in tile["crs"]

    assert tile["classification_histogram"] == {"2": 2, "3": 1, "6": 1}
    assert tile["return_number_histogram"] == {"1": 3, "2": 1}

    # 4 points over a 10 x 10 m footprint.
    assert tile["density_estimate_points_per_m2"] == pytest.approx(0.04, abs=1e-6)

    bounds = tile["bounds"]
    assert bounds["min_x"] == pytest.approx(0.0, abs=1e-6)
    assert bounds["min_y"] == pytest.approx(0.0, abs=1e-6)
    assert bounds["min_z"] == pytest.approx(10.0, abs=1e-6)
    assert bounds["max_x"] == pytest.approx(10.0, abs=1e-6)
    assert bounds["max_y"] == pytest.approx(10.0, abs=1e-6)
    assert bounds["max_z"] == pytest.approx(12.0, abs=1e-6)
    assert report["union_bounds"] == bounds

    assert tile["intensity"]["min"] == 100
    assert tile["intensity"]["max"] == 400

    # Header creation date is emitted as an ISO string (fixture writes 2021-06-15).
    assert tile["creation_date"] == "2021-06-15"

    # Point format 3 carries gps_time; min/max come from the chunked pass.
    assert tile["gps_time_present"] is True
    assert tile["gps_time_min"] == pytest.approx(min(gps_time))
    assert tile["gps_time_max"] == pytest.approx(max(gps_time))

    assert report["crs"]["confirmed"] == ["EPSG:25830"]
    assert report["crs"]["agree"] is True
    assert report["crs"]["missing_or_unknown"] == []


def test_creation_date_unconfirmed_when_header_date_absent():
    # No creation date on the header -> literal UNCONFIRMED (never a guess).
    import types

    header = types.SimpleNamespace(creation_date=None)
    assert inspect._creation_date(header) == "UNCONFIRMED"


def test_missing_crs_is_unconfirmed(tmp_path):
    path = _write_tile(tmp_path / "raw" / "laz", "tile", crs_epsg=None)

    rc, out, err = _run(tmp_path)
    assert rc == 0, err
    report = json.loads(out)

    tile = report["tiles"][0]
    assert tile["crs"] == "UNCONFIRMED"
    assert tile["crs_source"] == "none"
    assert report["crs"]["confirmed"] == []
    assert report["crs"]["missing_or_unknown"] == [path.name]
    # No confirmed CRS means nothing disagrees.
    assert report["crs"]["agree"] is True


def test_missing_default_dir_exits_2(tmp_path):
    rc, out, err = _run(tmp_path)
    assert rc == 2
    assert "raw tile directory not found" in err
    assert out.strip() == ""


def test_empty_default_dir_exits_2(tmp_path):
    (tmp_path / "raw" / "laz").mkdir(parents=True)
    rc, out, err = _run(tmp_path)
    assert rc == 2
    assert "no .laz/.las tiles found" in err
    assert out.strip() == ""


@pytest.mark.parametrize("argv", [("--chunk-size", "2"), ("--chunk-size=2",)])
def test_chunk_size_keeps_histograms(tmp_path, argv):
    _write_tile(tmp_path / "raw" / "laz", "tile")
    rc, out, err = _run(tmp_path, argv)
    assert rc == 0, err
    tile = json.loads(out)["tiles"][0]
    assert tile["classification_histogram"] == {"2": 2, "3": 1, "6": 1}
    assert tile["return_number_histogram"] == {"1": 3, "2": 1}


@pytest.mark.parametrize("argv", [("--chunk-size", "0"), ("--chunk-size",), ("--bogus",)])
def test_bad_usage_exits_2(tmp_path, argv):
    _write_tile(tmp_path / "raw" / "laz", "tile")
    rc, out, err = _run(tmp_path, argv)
    assert rc == 2
    assert out.strip() == ""
    assert "pnoa_preprocessor inspect:" in err


def test_corrupt_tile_reports_error_and_returns_1(tmp_path):
    folder = tmp_path / "raw" / "laz"
    good = _write_tile(folder, "good")
    (folder / "broken.laz").write_bytes(b"not a las/laz file")

    rc, out, err = _run(tmp_path)
    assert rc == 1
    assert "broken.laz" in err

    report = json.loads(out)
    assert report["file_count"] == 1
    assert [t["file"] for t in report["tiles"]] == [good.name]
    assert [e["file"] for e in report["errors"]] == ["broken.laz"]


def test_multiple_tiles_union_bounds(tmp_path):
    folder = tmp_path / "raw" / "laz"
    _write_tile(folder, "a")
    # The second tile sits 1000 m to the east (shift the actual coordinates;
    # header offsets only change the integer encoding, not the position).
    _write_tile(folder, "b", x=[value + 1000.0 for value in _X])

    rc, out, err = _run(tmp_path)
    assert rc == 0, err
    report = json.loads(out)

    assert report["file_count"] == 2
    assert report["total_points"] == 8

    union = report["union_bounds"]
    assert union["min_x"] == pytest.approx(0.0, abs=1e-6)
    assert union["max_x"] == pytest.approx(1010.0, abs=1e-6)
    assert union["min_y"] == pytest.approx(0.0, abs=1e-6)
    assert union["max_y"] == pytest.approx(10.0, abs=1e-6)

    assert report["crs"]["distinct"] == ["EPSG:25830"]
    assert report["crs"]["agree"] is True


def test_explicit_glob_input(tmp_path):
    folder = tmp_path / "raw" / "laz"
    path = _write_tile(folder, "tile")

    rc, out, err = _run(tmp_path, (str(folder / "*.la[sz]"),))
    assert rc == 0, err
    report = json.loads(out)
    assert [t["file"] for t in report["tiles"]] == [path.name]


# ---------------------------------------------------------------------------
# Optional ``--route`` coverage report (SPEC 9.1).
# ---------------------------------------------------------------------------

# Two points spanning 1000 m in x and y, so the tile header bounds are a real
# 1 x 1 km footprint rather than the 10 x 10 m default fixture.
_KM_X = [0.0, 1000.0, 500.0, 2.0]
_KM_Y = [0.0, 0.0, 1000.0, 6.0]


def _write_route(path, coordinates, *, geometry="LineString"):
    """Write a minimal route GeoJSON (FeatureCollection) under ``tmp_path``."""
    doc = {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "properties": {},
                "geometry": {"type": geometry, "coordinates": coordinates},
            }
        ],
    }
    path.write_text(json.dumps(doc), encoding="utf-8")
    return path


def test_route_coverage_inside_tiles(tmp_path):
    folder = tmp_path / "raw" / "laz"
    tile_a = _write_tile(folder, "a", x=_KM_X, y=_KM_Y)
    tile_b = _write_tile(
        folder,
        "b",
        x=[value + 1000.0 for value in _KM_X],
        y=_KM_Y,
    )
    # A line running from inside tile a to inside tile b (EPSG:25830).
    route = _write_route(
        tmp_path / "route.geojson", [[100.0, 100.0], [1500.0, 900.0]]
    )

    rc, out, err = _run(
        tmp_path,
        ("--route", str(route), "--route-crs", "EPSG:25830", "--tile-buffer-m", "50"),
    )
    assert rc == 0, err
    coverage = json.loads(out)["coverage"]

    assert coverage["route_file"] == route.name
    assert coverage["route_crs"] == "EPSG:25830"
    assert "25830" in coverage["tile_crs"]

    route_bbox = coverage["route_bbox"]
    assert route_bbox["min_x"] == pytest.approx(100.0)
    assert route_bbox["min_y"] == pytest.approx(100.0)
    assert route_bbox["max_x"] == pytest.approx(1500.0)
    assert route_bbox["max_y"] == pytest.approx(900.0)

    # Buffer is applied on every side of the route bbox.
    assert coverage["route_buffer_m"] == pytest.approx(50.0)
    buffered = coverage["buffered_bbox"]
    assert buffered["min_x"] == pytest.approx(50.0)
    assert buffered["min_y"] == pytest.approx(50.0)
    assert buffered["max_x"] == pytest.approx(1550.0)
    assert buffered["max_y"] == pytest.approx(950.0)

    # Both tiles overlap the buffered route bbox.
    assert set(coverage["intersecting_tiles"]) == {tile_a.name, tile_b.name}
    assert coverage["intersecting_tile_count"] == 2

    # The union of both tiles contains the whole buffered route bbox.
    assert coverage["covered"] is True
    gaps = coverage["gaps_m"]
    assert set(gaps) == {"west", "south", "east", "north"}
    for side in ("west", "south", "east", "north"):
        assert gaps[side] == pytest.approx(0.0, abs=1e-6)


def test_route_coverage_gap_when_extends_past_tiles(tmp_path):
    folder = tmp_path / "raw" / "laz"
    _write_tile(folder, "a", x=_KM_X, y=_KM_Y)
    # The route runs 500 m past the eastern edge of the only tile.
    route = _write_route(
        tmp_path / "route.geojson", [[100.0, 100.0], [1500.0, 500.0]]
    )

    rc, out, err = _run(
        tmp_path,
        ("--route", str(route), "--route-crs", "EPSG:25830", "--tile-buffer-m", "0"),
    )
    assert rc == 0, err
    coverage = json.loads(out)["coverage"]

    assert coverage["covered"] is False
    gaps = coverage["gaps_m"]
    # The tile union stops at x == 1000, so the east side is short by 500 m.
    assert gaps["east"] == pytest.approx(500.0, abs=1e-3)
    assert gaps["west"] == pytest.approx(0.0, abs=1e-6)
    assert gaps["south"] == pytest.approx(0.0, abs=1e-6)
    assert gaps["north"] == pytest.approx(0.0, abs=1e-6)


def test_route_coverage_fails_on_bad_route_crs(tmp_path):
    folder = tmp_path / "raw" / "laz"
    _write_tile(folder, "tile")
    route = _write_route(
        tmp_path / "route.geojson", [[0.0, 0.0], [1.0, 1.0]]
    )

    rc, out, err = _run(
        tmp_path,
        ("--route", str(route), "--route-crs", "NOT_A_CRS"),
    )
    # A route CRS that pyproj cannot transform is a hard failure: no JSON report.
    assert rc == 2
    assert "coverage" not in out
    lowered = err.lower()
    assert "route" in lowered
    assert "transform" in lowered or "crs" in lowered


def test_route_coverage_absent_when_no_route(tmp_path):
    _write_tile(tmp_path / "raw" / "laz", "tile")

    rc, out, err = _run(tmp_path)
    assert rc == 0, err
    # Coverage is opt-in; without --route the key must not appear.
    assert "coverage" not in json.loads(out)

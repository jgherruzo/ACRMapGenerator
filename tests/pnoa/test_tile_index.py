"""Tests for the ``pnoa_preprocessor.tile_index`` module (SPEC 9.x).

Synthetic LAS/LAZ tiles only, written under pytest's ``tmp_path``; no network,
no real PNOA data and no reads outside the temporary tree.  The JSON keys and
literal values asserted here are the documented contract for
``tile_index.run(root=..., config=..., argv=[...])``: one JSON index
(``format == "pnoa_tile_index_v1"``) printed to stdout, deterministic ordering
by filename, ``UNCONFIRMED`` for missing CRS and for tiles absent from a
``--checksums`` file, and route coverage matching the ``inspect`` semantics
plus per-tile ``intersects_route_buffer`` flags.
"""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import pytest

laspy = pytest.importorskip(
    "laspy", reason="pnoa_preprocessor tile_index tests require laspy (pnoa_run env)"
)

import numpy as np  # noqa: E402
import pyproj  # noqa: E402

from pnoa_preprocessor import tile_index  # noqa: E402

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


def _run(root, argv=(), config=None):
    """Call tile_index.run and return (exit_code, stdout_text, stderr_text)."""
    import contextlib
    import io

    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        rc = tile_index.run(
            root=root, config={} if config is None else config, argv=list(argv)
        )
    return rc, out.getvalue(), err.getvalue()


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


# ---------------------------------------------------------------------------
# 1. Single-tile index.
# ---------------------------------------------------------------------------


def test_single_tile_index_fields(tmp_path):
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

    assert report["format"] == "pnoa_tile_index_v1"
    assert Path(report["root"]) == tmp_path
    assert Path(report["raw_dir"]) == tmp_path / "raw" / "laz"
    assert report["tile_count"] == 1
    assert report["total_points"] == 4

    tile = report["tiles"][0]
    # Stable tile id is the filename stem.
    assert tile["tile_id"] == "tile"
    assert tile["file"] == path.name
    assert tile["relative_path"] == str(path.relative_to(tmp_path))
    assert tile["point_count"] == 4

    bounds = tile["bounds"]
    assert bounds["min_x"] == pytest.approx(0.0, abs=1e-6)
    assert bounds["min_y"] == pytest.approx(0.0, abs=1e-6)
    assert bounds["min_z"] == pytest.approx(10.0, abs=1e-6)
    assert bounds["max_x"] == pytest.approx(10.0, abs=1e-6)
    assert bounds["max_y"] == pytest.approx(10.0, abs=1e-6)
    assert bounds["max_z"] == pytest.approx(12.0, abs=1e-6)
    assert report["union_bounds"] == bounds

    # CRS decoded from the header the fixture wrote (never guessed).
    assert "25830" in tile["source_crs"]
    assert tile["crs_source"] == "header"
    assert "bounds_crs" in tile
    assert report["crs"]["confirmed"] == ["EPSG:25830"]
    assert report["crs"]["agree"] is True
    assert report["crs"]["missing_or_unknown"] == []

    # Point chunk was read: histogram is present.
    assert tile["class_histogram"] == {"2": 2, "3": 1, "6": 1}

    metadata = tile["acquisition_source_metadata"]
    assert {
        "las_version",
        "point_format",
        "creation_date",
        "generating_software",
        "system_identifier",
        "gps_time_present",
        "rgb_present",
        "nir_present",
    }.issubset(metadata)
    assert metadata["point_format"] == 3
    assert metadata["gps_time_present"] is True
    assert metadata["creation_date"] == "2021-06-15"

    vertical = tile["vertical_reference_status"]
    assert {"configured", "header_vertical_crs", "note"}.issubset(vertical)

    # No --checksums file: the checksum is unknown, never invented.
    assert tile["checksum_sha256"] == "UNCONFIRMED"


# ---------------------------------------------------------------------------
# 2. Deterministic ordering, union bounds and point totals.
# ---------------------------------------------------------------------------


def test_two_tiles_deterministic_order_and_union(tmp_path):
    folder = tmp_path / "raw" / "laz"
    # Write out of order; the index must still be sorted by filename.
    _write_tile(folder, "b", x=[value + 1000.0 for value in _X])
    _write_tile(folder, "a")

    rc, out, err = _run(tmp_path)
    assert rc == 0, err
    report = json.loads(out)

    assert report["tile_count"] == 2
    assert report["total_points"] == 8
    assert [tile["tile_id"] for tile in report["tiles"]] == ["a", "b"]

    union = report["union_bounds"]
    assert union["min_x"] == pytest.approx(0.0, abs=1e-6)
    assert union["max_x"] == pytest.approx(1010.0, abs=1e-6)
    assert union["min_y"] == pytest.approx(0.0, abs=1e-6)
    assert union["max_y"] == pytest.approx(10.0, abs=1e-6)
    assert union["min_z"] == pytest.approx(10.0, abs=1e-6)
    assert union["max_z"] == pytest.approx(12.0, abs=1e-6)

    assert report["crs"]["distinct"] == ["EPSG:25830"]
    assert report["crs"]["agree"] is True


# ---------------------------------------------------------------------------
# 3. --checksums SHA256SUMS parsing and missing file handling.
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("separator", ["  ", " *"])
def test_checksums_file_supplies_checksum(tmp_path, separator):
    tile_a = _write_tile(tmp_path, "a")
    tile_b = _write_tile(tmp_path, "b")
    digest = "a" * 64
    checksums = tmp_path / "SHA256SUMS"
    # ``hash  filename`` and ``hash *filename`` are both valid SHA256SUMS lines.
    checksums.write_text(
        f"{digest}{separator}{tile_a.name}\n", encoding="utf-8"
    )

    rc, out, err = _run(
        tmp_path,
        ("--checksums", str(checksums), str(tile_a), str(tile_b)),
    )
    assert rc == 0, err
    tiles = {tile["tile_id"]: tile for tile in json.loads(out)["tiles"]}

    assert tiles["a"]["checksum_sha256"] == digest
    # Not listed in the checksums file -> UNCONFIRMED, not a guessed value.
    assert tiles["b"]["checksum_sha256"] == "UNCONFIRMED"


def test_missing_checksums_file_exits_2(tmp_path):
    tile = _write_tile(tmp_path, "a")
    missing = tmp_path / "does-not-exist.sha256"

    rc, out, err = _run(tmp_path, ("--checksums", str(missing), str(tile)))
    assert rc == 2
    assert out.strip() == ""
    assert "checksum" in err.lower() or "not found" in err.lower()


# ---------------------------------------------------------------------------
# 4. --route coverage and per-tile intersects_route_buffer flags.
# ---------------------------------------------------------------------------

# Two points spanning 1000 m in x and y, so the header bounds are a real
# 1 x 1 km footprint rather than the 10 x 10 m default fixture.
_KM_X = [0.0, 1000.0, 500.0, 2.0]
_KM_Y = [0.0, 0.0, 1000.0, 6.0]


def test_route_coverage_marks_intersecting_tiles(tmp_path):
    folder = tmp_path / "raw" / "laz"
    tile_a = _write_tile(folder, "a", x=_KM_X, y=_KM_Y)
    tile_b = _write_tile(
        folder, "b", x=[value + 1000.0 for value in _KM_X], y=_KM_Y
    )
    route = _write_route(
        tmp_path / "route.geojson", [[100.0, 100.0], [1500.0, 900.0]]
    )

    rc, out, err = _run(
        tmp_path,
        ("--route", str(route), "--route-crs", "EPSG:25830", "--tile-buffer-m", "50"),
    )
    assert rc == 0, err
    report = json.loads(out)

    # Every tile record carries the boolean when --route is given.
    flags = {tile["tile_id"]: tile["intersects_route_buffer"] for tile in report["tiles"]}
    assert flags == {"a": True, "b": True}

    coverage = report["route_coverage"]
    assert coverage["route_file"] == route.name
    assert coverage["route_crs"] == "EPSG:25830"
    assert "25830" in coverage["tile_crs"]

    route_bbox = coverage["route_bbox"]
    assert route_bbox["min_x"] == pytest.approx(100.0)
    assert route_bbox["min_y"] == pytest.approx(100.0)
    assert route_bbox["max_x"] == pytest.approx(1500.0)
    assert route_bbox["max_y"] == pytest.approx(900.0)

    assert coverage["route_buffer_m"] == pytest.approx(50.0)
    buffered = coverage["buffered_bbox"]
    assert buffered["min_x"] == pytest.approx(50.0)
    assert buffered["min_y"] == pytest.approx(50.0)
    assert buffered["max_x"] == pytest.approx(1550.0)
    assert buffered["max_y"] == pytest.approx(950.0)

    # intersect fields match inspect coverage plus the id list.
    assert set(coverage["intersecting_tiles"]) == {tile_a.name, tile_b.name}
    assert set(coverage["intersecting_tile_ids"]) == {"a", "b"}
    assert coverage["intersecting_tile_count"] == 2

    assert coverage["covered"] is True
    for side in ("west", "south", "east", "north"):
        assert coverage["gaps_m"][side] == pytest.approx(0.0, abs=1e-6)


def test_route_outside_tiles_reports_gap(tmp_path):
    folder = tmp_path / "raw" / "laz"
    _write_tile(folder, "a", x=_KM_X, y=_KM_Y)
    # Route is 10 km away from the only tile.
    route = _write_route(
        tmp_path / "route.geojson", [[10000.0, 10000.0], [10100.0, 10100.0]]
    )

    rc, out, err = _run(
        tmp_path,
        ("--route", str(route), "--route-crs", "EPSG:25830", "--tile-buffer-m", "0"),
    )
    assert rc == 0, err
    report = json.loads(out)

    assert report["tiles"][0]["intersects_route_buffer"] is False

    coverage = report["route_coverage"]
    assert coverage["intersecting_tiles"] == []
    assert coverage["intersecting_tile_ids"] == []
    assert coverage["intersecting_tile_count"] == 0
    assert coverage["tile_union_bounds"] is None
    assert coverage["covered"] is False
    # No tile covers the 100 x 100 m route, so both sides report the gap.
    assert coverage["gaps_m"]["west"] == pytest.approx(100.0, abs=1e-3)
    assert coverage["gaps_m"]["east"] == pytest.approx(100.0, abs=1e-3)
    assert coverage["gaps_m"]["south"] == pytest.approx(100.0, abs=1e-3)
    assert coverage["gaps_m"]["north"] == pytest.approx(100.0, abs=1e-3)


# ---------------------------------------------------------------------------
# 5. --header-only skips the point chunk but keeps header facts.
# ---------------------------------------------------------------------------


def test_header_only_nulls_histogram(tmp_path):
    _write_tile(tmp_path / "raw" / "laz", "tile")

    rc, out, err = _run(tmp_path, ("--header-only",))
    assert rc == 0, err
    tile = json.loads(out)["tiles"][0]

    assert tile["class_histogram"] is None
    # Header-derived facts remain available.
    assert tile["point_count"] == 4
    assert tile["bounds"]["min_x"] == pytest.approx(0.0, abs=1e-6)
    assert tile["bounds"]["max_x"] == pytest.approx(10.0, abs=1e-6)
    assert "25830" in tile["source_crs"]


# ---------------------------------------------------------------------------
# 6. Missing CRS is UNCONFIRMED and route coverage refuses to guess.
# ---------------------------------------------------------------------------


def test_missing_crs_is_unconfirmed(tmp_path):
    path = _write_tile(tmp_path / "raw" / "laz", "tile", crs_epsg=None)

    rc, out, err = _run(tmp_path)
    assert rc == 0, err
    report = json.loads(out)

    tile = report["tiles"][0]
    assert tile["source_crs"] == "UNCONFIRMED"
    assert tile["crs_source"] == "none"
    # Bounds are header coords but source CRS is unknown: never invent bounds_crs (D-0014).
    assert tile["bounds_crs"] == "UNCONFIRMED"
    assert report["crs"]["confirmed"] == []
    assert report["crs"]["missing_or_unknown"] == [path.name]
    assert report["crs"]["agree"] is True


def test_missing_crs_bounds_crs_not_configured_crs(tmp_path):
    _write_tile(tmp_path / "raw" / "laz", "tile", crs_epsg=None)

    rc, out, err = _run(
        tmp_path, config={"dataset": {"horizontal_crs": "EPSG:32630"}}
    )
    assert rc == 0, err
    tile = json.loads(out)["tiles"][0]

    assert tile["source_crs"] == "UNCONFIRMED"
    assert tile["bounds_crs"] == "UNCONFIRMED"
    assert tile["bounds_crs"] != "EPSG:32630"


def test_route_with_missing_crs_exits_2(tmp_path):
    _write_tile(tmp_path / "raw" / "laz", "tile", crs_epsg=None)
    route = _write_route(
        tmp_path / "route.geojson", [[0.0, 0.0], [1.0, 1.0]]
    )

    rc, out, err = _run(
        tmp_path,
        ("--route", str(route), "--route-crs", "EPSG:25830"),
    )
    # No confirmed tile CRS means coverage is impossible: fail, never assume.
    assert rc == 2
    assert out.strip() == ""
    lowered = err.lower()
    assert "unconfirmed" in lowered or "crs" in lowered


# ---------------------------------------------------------------------------
# 7. --out writes the same JSON it prints.
# ---------------------------------------------------------------------------


def test_out_file_matches_stdout_json(tmp_path):
    _write_tile(tmp_path / "raw" / "laz", "tile")
    out_path = tmp_path / "index.json"

    rc, out, err = _run(tmp_path, ("--out", str(out_path)))
    assert rc == 0, err
    assert out_path.is_file()

    printed = json.loads(out)
    written = json.loads(out_path.read_text(encoding="utf-8"))
    assert written == printed
    assert printed["format"] == "pnoa_tile_index_v1"

"""Tests for ``pnoa_preprocessor.validate`` (SPEC 9.8, 14, 15; T-23).

Synthetic LAS/LAZ tile and GeoTIFF DTM only, written under pytest's
``tmp_path``; no network and no real PNOA data.  The minimal valid dataset is
one EPSG:25830 tile under ``raw/laz/``, a tiled EPSG:25830 DTM under
``processed/terrain/`` and a manifest under ``processed/metadata/`` whose
recorded SHA-256 matches the tile, so ``validate.run`` returns 0.  A checksum
mismatch, a missing manifest and an unknown vertical reference are hard
failures (rc 2, ``production_blocked`` true); verified vertical reference is
supplied by ``dtm.VERTICAL_REFERENCE`` when nothing else records it.
"""

from __future__ import annotations

import contextlib
import hashlib
import io
import json
from pathlib import Path

import pytest

laspy = pytest.importorskip(
    "laspy", reason="pnoa_preprocessor validate tests require laspy (pnoa_run env)"
)
rasterio = pytest.importorskip(  # noqa: F841
    "rasterio", reason="pnoa_preprocessor validate tests require rasterio (pnoa_run env)"
)

import numpy as np  # noqa: E402
import pyproj  # noqa: E402

from pnoa_preprocessor import dtm, validate  # noqa: E402

_EPSG = 25830
_X = [0.0, 10.0, 5.0, 2.0]
_Y = [0.0, 0.0, 10.0, 6.0]
_Z = [10.0, 10.0, 12.0, 11.0]
_CLASSIFICATION = [2, 2, 3, 6]  # ground, ground, vegetation, building


def _run(root, argv=(), config=None):
    """Call validate.run and return (exit_code, stdout_text, stderr_text)."""
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        rc = validate.run(
            root=root, config={} if config is None else config, argv=list(argv)
        )
    return rc, out.getvalue(), err.getvalue()


def _write_tile(folder, name="tile"):
    """Write a tiny point-format-3 tile; prefer LAZ, fall back to LAS."""
    folder.mkdir(parents=True, exist_ok=True)
    header = laspy.LasHeader(point_format=3, version="1.2")
    header.scales = np.array([0.01, 0.01, 0.01])
    header.offsets = np.zeros(3, dtype=float)
    header.add_crs(pyproj.CRS.from_epsg(_EPSG))

    las = laspy.LasData(header)
    las.x = np.asarray(_X, dtype=float)
    las.y = np.asarray(_Y, dtype=float)
    las.z = np.asarray(_Z, dtype=float)
    las.classification = np.asarray(_CLASSIFICATION, dtype=np.uint8)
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


def _write_dtm(path):
    """Write a tiny tiled EPSG:25830 DTM (all pixels valid, NoData set)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    data = np.full((4, 4), 10.0, dtype=np.float32)
    profile = {
        "driver": "GTiff",
        "dtype": "float32",
        "nodata": -9999.0,
        "width": 4,
        "height": 4,
        "count": 1,
        "crs": f"EPSG:{_EPSG}",
        "transform": rasterio.transform.from_origin(0.0, 4.0, 1.0, 1.0),
        "tiled": True,
        "blockxsize": 256,
        "blockysize": 256,
        "compress": "deflate",
    }
    with rasterio.open(path, "w", **profile) as ds:
        ds.write(data, 1)
    return path


def _sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _write_manifest(root, tile, *, checksum=None):
    """Write the default manifest; no vertical block is recorded on purpose."""
    path = root / "processed" / "metadata" / "manifest.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(
            {
                "format": "pnoa_manifest_v1",
                "inputs": [
                    {
                        "file": tile.name,
                        "tile_id": tile.stem,
                        "checksum_sha256": _sha256(tile)
                        if checksum is None
                        else checksum,
                    }
                ],
                "outputs": [],
                "errors": [],
                "horizontal_crs": "EPSG:25830",
            }
        ),
        encoding="utf-8",
    )
    return path


def _write_tile_index(root, tile):
    """Write a tile index whose bounds are copied from the tile header."""
    with laspy.open(tile) as reader:
        header = reader.header
        bounds = {
            "min_x": float(header.mins[0]),
            "min_y": float(header.mins[1]),
            "min_z": float(header.mins[2]),
            "max_x": float(header.maxs[0]),
            "max_y": float(header.maxs[1]),
            "max_z": float(header.maxs[2]),
        }
    path = root / "processed" / "metadata" / "tile_index.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(
            {
                "format": "pnoa_tile_index_v1",
                "tile_count": 1,
                "tiles": [
                    {"tile_id": tile.stem, "file": tile.name, "bounds": bounds}
                ],
            }
        ),
        encoding="utf-8",
    )
    return path


def _config(vertical_status="UNCONFIRMED"):
    return {
        "dataset": {
            "horizontal_crs": "EPSG:25830",
            "vertical_reference_status": vertical_status,
        },
        "validation": {"require_known_vertical_reference": True},
    }


def _make_dataset(root, *, checksum=None, with_manifest=True):
    """Create tiles + DTM (+ manifest/index) at validate's default paths."""
    tile = _write_tile(root / "raw" / "laz")
    dtm_path = _write_dtm(root / "processed" / "terrain" / "dtm.tif")
    manifest_path = (
        _write_manifest(root, tile, checksum=checksum) if with_manifest else None
    )
    _write_tile_index(root, tile)
    return tile, dtm_path, manifest_path


def _check(report, name):
    return [check for check in report["checks"] if check["name"] == name]


# ---------------------------------------------------------------------------
# Minimal valid dataset: rc 0, vertical verified via dtm.VERTICAL_REFERENCE.
# ---------------------------------------------------------------------------


def test_valid_dataset_passes_and_writes_report(tmp_path):
    tile, dtm_path, manifest_path = _make_dataset(tmp_path)
    # Nothing in config/manifest/sidecar records a verified vertical reference:
    # validate must take it from dtm.VERTICAL_REFERENCE (status "verified").
    assert dtm.VERTICAL_REFERENCE["status"] == "verified"
    assert not Path(str(dtm_path) + ".json").exists()

    rc, out, err = _run(tmp_path, config=_config())
    assert rc == 0, err
    assert err == ""
    report = json.loads(out)

    assert report["format"] == "pnoa_validation_v1"
    assert report["command"] == "validate"
    assert report["status"] in {"pass", "warn"}
    assert report["production_blocked"] is False
    assert report["failures"] == []
    assert report["summary"]["failures"] == 0
    assert report["vertical_reference_status"] == dtm.VERTICAL_REFERENCE["status"]
    assert report["vertical_reference_verified"] is True

    # The default report path holds the same JSON that was printed.
    default_out = tmp_path / "processed" / "metadata" / "validation_report.json"
    assert default_out.is_file()
    assert json.loads(default_out.read_text(encoding="utf-8")) == report
    assert Path(str(default_out).replace(".json", ".md")).is_file()

    assert _check(report, "raw_checksum_match")[0]["status"] == "pass"
    assert _check(report, "raw_checksum_match")[0]["file"] == tile.name
    assert _check(report, "vertical_reference_known")[0]["status"] == "pass"
    assert manifest_path.is_file()


# ---------------------------------------------------------------------------
# Unknown vertical reference blocks production (rc 2).
# ---------------------------------------------------------------------------


def test_unknown_vertical_blocks_production(tmp_path, monkeypatch):
    _make_dataset(tmp_path)
    # validate falls back to dtm.VERTICAL_REFERENCE for an "unknown" status;
    # patch that authoritative block to "unknown" so no verified source
    # remains and the blocking branch is what is actually exercised.
    monkeypatch.setattr(
        dtm,
        "VERTICAL_REFERENCE",
        {**dtm.VERTICAL_REFERENCE, "status": "unknown"},
    )
    config = _config(vertical_status="unknown")
    assert config["validation"]["require_known_vertical_reference"] is True

    rc, out, err = _run(
        tmp_path,
        argv=("--require-known-vertical", "true"),
        config=config,
    )
    assert rc == 2, err
    report = json.loads(out)

    assert report["format"] == "pnoa_validation_v1"
    assert report["status"] == "fail"
    assert report["production_blocked"] is True
    assert report["vertical_reference_status"] == "unknown"
    assert report["vertical_reference_verified"] is False
    failed = _check(report, "vertical_reference_known")
    assert failed and failed[0]["status"] == "fail"
    assert failed[0] in report["failures"]


# ---------------------------------------------------------------------------
# Checksum mismatch and missing manifest are hard failures (rc 2).
# ---------------------------------------------------------------------------


def test_checksum_mismatch_exits_2(tmp_path):
    tile, _, _ = _make_dataset(tmp_path, checksum="0" * 64)
    assert _sha256(tile) != "0" * 64  # the recorded digest really is wrong

    rc, out, err = _run(tmp_path, config=_config())
    assert rc == 2, err
    report = json.loads(out)

    assert report["format"] == "pnoa_validation_v1"
    assert report["status"] == "fail"
    assert report["production_blocked"] is True
    failed = [
        check
        for check in _check(report, "raw_checksum_match")
        if check["status"] == "fail"
    ]
    assert failed and failed[0]["file"] == tile.name
    assert "checksum mismatch" in failed[0]["message"]


def test_missing_manifest_exits_2(tmp_path):
    _, _, manifest_path = _make_dataset(tmp_path, with_manifest=False)
    assert manifest_path is None
    assert not (
        tmp_path / "processed" / "metadata" / "manifest.json"
    ).exists()

    rc, out, err = _run(tmp_path, config=_config())
    assert rc == 2, err
    report = json.loads(out)

    assert report["format"] == "pnoa_validation_v1"
    assert report["status"] == "fail"
    assert report["production_blocked"] is True
    failed = _check(report, "manifest_present")
    assert failed and failed[0]["status"] == "fail"
    assert failed[0] in report["failures"]
    # The JSON report is still written on failure.
    default_out = tmp_path / "processed" / "metadata" / "validation_report.json"
    assert json.loads(default_out.read_text(encoding="utf-8")) == report

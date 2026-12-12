"""Tests for the ``pnoa_preprocessor.manifest`` module (SPEC 5/9, T-22).

Synthetic LAS/LAZ tiles only, written under pytest's ``tmp_path``; no network,
no real PNOA data and no reads outside the temporary tree.  The JSON keys and
literal values asserted here are the documented contract for
``manifest.run(root=..., config=..., argv=[...])``: one JSON manifest
(``format == "pnoa_manifest_v1"``) printed to stdout, raw inputs recorded as
immutable SHA-256 *references* (never hashed or modified), derived outputs
discovered under ``processed/`` and hashed, the horizontal-CRS aggregate and
vertical-reference block, the DTM resolution decision with its fallback
reason, and full provenance.  Missing CRS is recorded as ``UNCONFIRMED``
(never guessed, rc 0); a missing checksums file, a missing raw directory and
an empty tile set are rc 2.
"""

from __future__ import annotations

import hashlib
import json
from datetime import date
from pathlib import Path

import pytest

laspy = pytest.importorskip("laspy")

import numpy as np  # noqa: E402
import pyproj  # noqa: E402

from pnoa_preprocessor import manifest  # noqa: E402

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
    """Call manifest.run and return (exit_code, stdout_text, stderr_text)."""
    import contextlib
    import io

    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        rc = manifest.run(
            root=root, config={} if config is None else config, argv=list(argv)
        )
    return rc, out.getvalue(), err.getvalue()


def _dense_ground(folder, name, n=20):
    """400 class-2 points over 10 x 10 m => exactly 4 ground pts/m^2."""
    coords = np.linspace(0.0, 10.0, n)
    grid_x, grid_y = np.meshgrid(coords, coords)
    x = grid_x.ravel()
    y = grid_y.ravel()
    z = np.full(x.size, 10.0)
    return _write_tile(
        folder,
        name,
        x=x,
        y=y,
        z=z,
        classification=np.full(x.size, 2, dtype=np.uint8),
        return_number=np.ones(x.size, dtype=np.uint8),
        intensity=np.full(x.size, 200, dtype=np.uint16),
    )


# ---------------------------------------------------------------------------
# 1. Single-tile manifest fields.
# ---------------------------------------------------------------------------


def test_single_tile_manifest_fields(tmp_path):
    path = _write_tile(
        tmp_path / "raw" / "laz",
        "tile",
        gps_time=[10.5, 20.25, 30.75, 40.0],
        creation_date=date(2021, 6, 15),
    )

    rc, out, err = _run(tmp_path)
    assert rc == 0, err
    assert err == ""
    report = json.loads(out)

    assert report["format"] == "pnoa_manifest_v1"
    assert report["command"] == "manifest"
    assert Path(report["root"]) == tmp_path
    assert report["created_at"]
    assert report["counts"] == {"inputs": 1, "outputs": 0}
    assert report["errors"] == []
    # No processed/ dir existed before the run and the default --out is
    # excluded from discovery, so there are no outputs yet.
    assert report["outputs"] == []
    assert report["dtm"] is None
    assert report["tile_index"] is None

    # Default out: <root>/processed/metadata/manifest.json, same JSON.
    default_out = tmp_path / "processed" / "metadata" / "manifest.json"
    assert default_out.is_file()
    assert json.loads(default_out.read_text(encoding="utf-8")) == report

    tile = report["inputs"][0]
    assert tile["tile_id"] == "tile"
    assert tile["file"] == path.name
    assert tile["relative_path"] == str(path.relative_to(tmp_path))
    assert tile["point_count"] == 4
    assert tile["class_histogram"] == {"2": 2, "3": 1, "6": 1}

    bounds = tile["bounds"]
    assert bounds["min_x"] == pytest.approx(0.0, abs=1e-6)
    assert bounds["min_y"] == pytest.approx(0.0, abs=1e-6)
    assert bounds["min_z"] == pytest.approx(10.0, abs=1e-6)
    assert bounds["max_x"] == pytest.approx(10.0, abs=1e-6)
    assert bounds["max_y"] == pytest.approx(10.0, abs=1e-6)
    assert bounds["max_z"] == pytest.approx(12.0, abs=1e-6)

    assert "25830" in tile["source_crs"]
    assert tile["crs_source"] == "header"
    assert tile["bounds_crs"] == tile["source_crs"]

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

    # No --checksums file: the checksum is a reference, never computed here.
    assert tile["checksum_sha256"] == "UNCONFIRMED"
    assert tile["sha256"] == tile["checksum_sha256"]
    assert tile["immutable"] is True
    assert tile["immutable_source"] is True

    vertical = tile["vertical_reference_status"]
    assert {"configured", "header_vertical_crs", "note"}.issubset(vertical)
    # config={} carries no dataset section, so nothing is configured.
    assert vertical["configured"] == "UNCONFIRMED"
    assert vertical["header_vertical_crs"] == "unknown"

    # Horizontal CRS aggregate from the tile header.
    assert report["crs"]["horizontal"] == "EPSG:25830"
    assert report["crs"]["distinct"] == ["EPSG:25830"]
    assert report["crs"]["confirmed"] == ["EPSG:25830"]
    assert report["crs"]["agree"] is True
    assert report["crs"]["missing_or_unknown"] == []
    assert report["horizontal_crs"] == "EPSG:25830"

    # Configured (top-level) vertical status vs the dtm vertical block.
    assert report["vertical_reference_status"] == "UNCONFIRMED"
    assert report["dataset"]["vertical_reference_status"] == "UNCONFIRMED"
    vertical_block = report["vertical_reference"]
    assert vertical_block["status"] == "verified"
    assert vertical_block["source_decision"] == "D-0032"
    assert vertical_block["transformation"] is None
    assert vertical_block["z_values_preserved"] is True

    # Sparse tile (2 ground pts / 100 m^2): 1.0 m fallback, never upsampled.
    assert report["resolution_m"] == pytest.approx(1.0)
    assert report["chosen_resolution_m"] == pytest.approx(1.0)
    assert report["target_resolution_m"] == pytest.approx(0.5)
    assert report["fallback_resolution_m"] == pytest.approx(1.0)
    assert "fallback" in report["resolution_reason"]
    assert report["fallback_reason"] == report["resolution_reason"]

    decisions = report["resolution_decisions"]
    assert decisions is not None
    assert decisions["chosen_resolution_m"] == pytest.approx(1.0)
    assert decisions["all_tiles_support_target"] is False
    assert decisions["limiting_tiles"] == [path.name]
    assert decisions["tiles"][0]["ground_point_count"] == 2
    assert decisions["tiles"][0]["ground_density_per_m2"] == pytest.approx(0.02)

    resolution = report["resolution"]
    assert resolution["chosen_resolution_m"] == pytest.approx(1.0)
    assert resolution["target_resolution_m"] == pytest.approx(0.5)
    assert resolution["fallback_resolution_m"] == pytest.approx(1.0)
    assert resolution["reason"] == report["resolution_reason"]
    assert resolution["fallback_reason"] == report["fallback_reason"]
    assert resolution["decisions"] == decisions

    provenance = report["provenance"]
    assert provenance["software"]["python"]
    assert provenance["config"] == {}
    fingerprint = provenance["config_fingerprint"]
    assert len(fingerprint) == 64
    assert all(char in "0123456789abcdef" for char in fingerprint)
    assert {"D-0012", "D-0032"}.issubset(provenance["decisions"])
    assert provenance["originals_immutable"] is True
    assert provenance["inputs_count"] == 1
    assert provenance["outputs_count"] == 0

    assert report["originals_immutable"] is True
    assert "immutable" in report["immutability_note"].lower()


def test_configured_vertical_and_crs_propagate(tmp_path):
    _write_tile(tmp_path / "raw" / "laz", "tile")
    config = {
        "dataset": {
            "horizontal_crs": "EPSG:25830",
            "vertical_reference_status": "verify",
        }
    }

    rc, out, err = _run(tmp_path, config=config)
    assert rc == 0, err
    report = json.loads(out)

    assert report["vertical_reference_status"] == "verify"
    assert report["dataset"]["vertical_reference_status"] == "verify"
    assert report["dataset"]["horizontal_crs"] == "EPSG:25830"
    assert report["horizontal_crs"] == "EPSG:25830"
    tile = report["inputs"][0]
    assert tile["vertical_reference_status"]["configured"] == "verify"
    assert report["provenance"]["config"] == config


def test_dense_tile_supports_half_metre_resolution(tmp_path):
    _dense_ground(tmp_path / "raw" / "laz", "dense")

    rc, out, err = _run(tmp_path)
    assert rc == 0, err
    report = json.loads(out)

    tile = report["inputs"][0]
    assert tile["point_count"] == 400
    assert tile["class_histogram"] == {"2": 400}

    assert report["resolution_m"] == pytest.approx(0.5)
    assert report["chosen_resolution_m"] == pytest.approx(0.5)
    assert report["fallback_reason"] is None
    decisions = report["resolution_decisions"]
    assert decisions is not None
    assert decisions["all_tiles_support_target"] is True
    assert decisions["limiting_tiles"] == []
    assert decisions["tiles"][0]["ground_density_per_m2"] == pytest.approx(4.0)
    assert decisions["tiles"][0]["supports_target_resolution"] is True


# ---------------------------------------------------------------------------
# 2. Deterministic ordering of two tiles.
# ---------------------------------------------------------------------------


def test_two_tiles_deterministic_order(tmp_path):
    folder = tmp_path / "raw" / "laz"
    # Write out of order; the manifest must still be sorted by filename.
    _write_tile(folder, "b", x=[value + 1000.0 for value in _X])
    _write_tile(folder, "a")

    rc, out, err = _run(tmp_path)
    assert rc == 0, err
    report = json.loads(out)

    assert report["counts"] == {"inputs": 2, "outputs": 0}
    assert [tile["tile_id"] for tile in report["inputs"]] == ["a", "b"]
    assert [tile["point_count"] for tile in report["inputs"]] == [4, 4]
    assert report["provenance"]["inputs_count"] == 2
    assert report["crs"]["distinct"] == ["EPSG:25830"]
    assert report["crs"]["agree"] is True
    assert report["crs"]["missing_or_unknown"] == []


# ---------------------------------------------------------------------------
# 3. --checksums supplies the referenced checksum (and its alias).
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
    inputs = {tile["tile_id"]: tile for tile in json.loads(out)["inputs"]}

    assert inputs["a"]["checksum_sha256"] == digest
    assert inputs["a"]["sha256"] == digest
    # Not listed in the checksums file -> UNCONFIRMED, not a guessed value.
    assert inputs["b"]["checksum_sha256"] == "UNCONFIRMED"
    assert inputs["b"]["sha256"] == "UNCONFIRMED"


def test_missing_checksums_file_exits_2(tmp_path):
    tile = _write_tile(tmp_path, "a")
    missing = tmp_path / "does-not-exist.sha256"

    rc, out, err = _run(tmp_path, ("--checksums", str(missing), str(tile)))
    assert rc == 2
    assert out.strip() == ""
    assert "checksum" in err.lower() or "not found" in err.lower()


# ---------------------------------------------------------------------------
# 4/5. Missing CRS, missing raw dir and no tiles.
# ---------------------------------------------------------------------------


def test_missing_crs_is_unconfirmed_but_rc0(tmp_path):
    path = _write_tile(tmp_path / "raw" / "laz", "tile", crs_epsg=None)

    rc, out, err = _run(tmp_path)
    assert rc == 0, err
    report = json.loads(out)

    tile = report["inputs"][0]
    assert tile["source_crs"] == "UNCONFIRMED"
    assert tile["crs_source"] == "none"
    assert tile["bounds_crs"] == "UNCONFIRMED"
    assert report["crs"]["horizontal"] == "UNCONFIRMED"
    assert report["crs"]["distinct"] == ["UNCONFIRMED"]
    assert report["crs"]["confirmed"] == []
    assert report["crs"]["missing_or_unknown"] == [path.name]
    assert report["crs"]["agree"] is False
    assert report["horizontal_crs"] == "UNCONFIRMED"
    assert report["errors"] == []


def test_missing_crs_bounds_crs_not_configured_crs(tmp_path):
    _write_tile(tmp_path / "raw" / "laz", "tile", crs_epsg=None)

    rc, out, err = _run(
        tmp_path, config={"dataset": {"horizontal_crs": "EPSG:32630"}}
    )
    assert rc == 0, err
    report = json.loads(out)
    tile = report["inputs"][0]

    assert tile["source_crs"] == "UNCONFIRMED"
    # Bounds are header coords but the source CRS is unknown: never invent
    # bounds_crs from the configured CRS (D-0014).
    assert tile["bounds_crs"] == "UNCONFIRMED"
    assert tile["bounds_crs"] != "EPSG:32630"
    assert report["crs"]["horizontal"] == "UNCONFIRMED"
    assert report["crs"]["configured"] == "EPSG:32630"


def test_missing_raw_dir_exits_2(tmp_path):
    rc, out, err = _run(tmp_path)

    assert rc == 2
    assert out.strip() == ""
    assert "raw" in err.lower()


def test_no_tiles_exits_2(tmp_path):
    (tmp_path / "raw" / "laz").mkdir(parents=True)

    rc, out, err = _run(tmp_path)

    assert rc == 2
    assert out.strip() == ""
    lowered = err.lower()
    assert "tile" in lowered


# ---------------------------------------------------------------------------
# 6. --out writes the same JSON it prints.
# ---------------------------------------------------------------------------


def test_out_file_matches_stdout_json(tmp_path):
    _write_tile(tmp_path / "raw" / "laz", "tile")
    out_path = tmp_path / "manifest.json"

    rc, out, err = _run(tmp_path, ("--out", str(out_path)))
    assert rc == 0, err
    assert out_path.is_file()

    printed = json.loads(out)
    written = json.loads(out_path.read_text(encoding="utf-8"))
    assert written == printed
    assert printed["format"] == "pnoa_manifest_v1"
    # The manifest never lists itself as an output.
    assert printed["outputs"] == []


# ---------------------------------------------------------------------------
# 7. --header-only nulls the resolution (point chunks are not read).
# ---------------------------------------------------------------------------


def test_header_only_nulls_resolution(tmp_path):
    _write_tile(tmp_path / "raw" / "laz", "tile")

    rc, out, err = _run(tmp_path, ("--header-only",))
    assert rc == 0, err
    report = json.loads(out)

    assert report["resolution_m"] is None
    assert report["chosen_resolution_m"] is None
    assert report["resolution_decisions"] is None
    assert "header-only" in report["resolution_reason"]
    assert report["fallback_reason"] is None
    assert report["resolution"]["chosen_resolution_m"] is None
    assert report["resolution"]["decisions"] is None
    assert "header-only" in report["resolution"]["reason"]

    tile = report["inputs"][0]
    assert tile["class_histogram"] is None
    # Header-derived facts remain available.
    assert tile["point_count"] == 4
    assert tile["bounds"]["min_x"] == pytest.approx(0.0, abs=1e-6)
    assert "25830" in tile["source_crs"]


# ---------------------------------------------------------------------------
# 8. Outputs discovered under processed/ and hashed; --dtm/--index/--output.
# ---------------------------------------------------------------------------


def test_outputs_discovered_under_processed_and_hashed(tmp_path):
    _write_tile(tmp_path / "raw" / "laz", "tile")
    dtm_path = tmp_path / "processed" / "terrain" / "dtm.tif"
    dtm_path.parent.mkdir(parents=True, exist_ok=True)
    # The manifest only hashes derived outputs; it never parses them.
    content = b"synthetic-dtm-bytes-for-manifest-hashing"
    dtm_path.write_bytes(content)
    expected_sha256 = hashlib.sha256(content).hexdigest()

    rc, out, err = _run(tmp_path)
    assert rc == 0, err
    report = json.loads(out)

    assert report["counts"] == {"inputs": 1, "outputs": 1}
    output = report["outputs"][0]
    assert output["path"] == "processed/terrain/dtm.tif"
    assert output["relative_path"] == "processed/terrain/dtm.tif"
    assert output["file"] == "dtm.tif"
    assert output["type"] == "dtm"
    assert output["exists"] is True
    assert output["size_bytes"] == len(content)
    assert output["sha256"] == expected_sha256
    assert output["checksum_sha256"] == expected_sha256
    assert output["immutable"] is False
    assert output["immutable_source"] is False

    # A discovered dtm output also populates the dtm block; with no sidecar
    # its resolution falls back to the chosen resolution (1.0 m here).
    assert report["dtm"]["path"] == "processed/terrain/dtm.tif"
    assert report["dtm"]["exists"] is True
    assert report["dtm"]["resolution_m"] == pytest.approx(1.0)


def test_dtm_and_sidecar_options_record_blocks(tmp_path):
    _write_tile(tmp_path / "raw" / "laz", "tile")
    dtm_path = tmp_path / "processed" / "terrain" / "dtm.tif"
    dtm_path.parent.mkdir(parents=True, exist_ok=True)
    dtm_path.write_bytes(b"synthetic-dtm")
    sidecar = Path(str(dtm_path) + ".json")
    sidecar.write_text(json.dumps({"resolution_m": 0.5}), encoding="utf-8")

    rc, out, err = _run(
        tmp_path,
        ("--dtm", str(dtm_path), "--dtm-sidecar", str(sidecar)),
    )
    assert rc == 0, err
    report = json.loads(out)

    # The sidecar resolution wins over the sparse tile's chosen 1.0 m.
    assert report["dtm"]["path"] == "processed/terrain/dtm.tif"
    assert report["dtm"]["exists"] is True
    assert report["dtm"]["sidecar_path"] == "processed/terrain/dtm.tif.json"
    assert report["dtm"]["resolution_m"] == pytest.approx(0.5)

    by_file = {output["file"]: output for output in report["outputs"]}
    assert by_file["dtm.tif"]["type"] == "dtm"
    assert by_file["dtm.tif.json"]["type"] == "dtm_sidecar"
    assert by_file["dtm.tif"]["sha256"] is not None
    assert report["counts"]["outputs"] == 2


def test_missing_dtm_file_recorded_not_fatal(tmp_path):
    _write_tile(tmp_path / "raw" / "laz", "tile")
    missing_dtm = tmp_path / "processed" / "terrain" / "dtm.tif"

    rc, out, err = _run(tmp_path, ("--dtm", str(missing_dtm)))
    assert rc == 0, err
    report = json.loads(out)

    assert report["dtm"]["path"] == "processed/terrain/dtm.tif"
    assert report["dtm"]["exists"] is False
    assert report["dtm"]["resolution_m"] == pytest.approx(1.0)
    output = report["outputs"][0]
    assert output["type"] == "dtm"
    assert output["exists"] is False
    assert output["size_bytes"] is None
    assert output["sha256"] is None
    assert output["checksum_sha256"] is None


def test_index_and_output_options_recorded(tmp_path):
    _write_tile(tmp_path / "raw" / "laz", "tile")
    index_path = tmp_path / "tile_index.json"
    index_path.write_text(
        json.dumps(
            {
                "format": "pnoa_tile_index_v1",
                "tile_count": 1,
                "total_points": 4,
                "tiles": [{"tile_id": "tile", "point_count": 4}],
            }
        ),
        encoding="utf-8",
    )
    extra = tmp_path / "extra.bin"
    extra_content = b"extra-derived-output"
    extra.write_bytes(extra_content)

    rc, out, err = _run(
        tmp_path,
        ("--index", str(index_path), "--output", str(extra)),
    )
    assert rc == 0, err
    report = json.loads(out)

    assert report["tile_index"] == {
        "path": "tile_index.json",
        "tile_count": 1,
        "total_points": 4,
    }

    by_file = {output["file"]: output for output in report["outputs"]}
    assert set(by_file) == {"tile_index.json", "extra.bin"}
    assert by_file["tile_index.json"]["type"] == "tile_index"
    assert by_file["tile_index.json"]["exists"] is True
    assert by_file["extra.bin"]["type"] == "output"
    assert by_file["extra.bin"]["size_bytes"] == len(extra_content)
    assert by_file["extra.bin"]["sha256"] == hashlib.sha256(
        extra_content
    ).hexdigest()
    assert report["counts"]["outputs"] == 2


# ---------------------------------------------------------------------------
# 9. Immutability: raw inputs are referenced, never hashed or modified.
# ---------------------------------------------------------------------------


def test_raw_tile_unchanged_and_not_hashed(tmp_path):
    path = _write_tile(tmp_path / "raw" / "laz", "tile")
    before_bytes = path.read_bytes()
    before_stat = path.stat()

    rc, out, err = _run(tmp_path)
    assert rc == 0, err
    report = json.loads(out)

    # The manifest only read the tile: bytes and mtime are untouched.
    assert path.read_bytes() == before_bytes
    assert path.stat().st_mtime_ns == before_stat.st_mtime_ns
    assert path.stat().st_size == before_stat.st_size

    tile = report["inputs"][0]
    assert tile["immutable"] is True
    assert tile["immutable_source"] is True
    # Without a checksums file the reference stays UNCONFIRMED: the raw file
    # was not hashed to fill it in.
    assert tile["checksum_sha256"] == "UNCONFIRMED"
    assert tile["sha256"] == "UNCONFIRMED"
    assert report["originals_immutable"] is True
    assert report["provenance"]["originals_immutable"] is True


# ---------------------------------------------------------------------------
# 10. Output discovery exclusions: validation_report.* and _testtmp.
# ---------------------------------------------------------------------------


def test_discovery_excludes_validation_report_and_testtmp(tmp_path):
    _write_tile(tmp_path / "raw" / "laz", "tile")
    metadata = tmp_path / "processed" / "metadata"
    metadata.mkdir(parents=True)
    (metadata / "validation_report.json").write_text(
        '{"format": "validation"}\n', encoding="utf-8"
    )
    (metadata / "validation_report.md").write_text(
        "# validation report\n", encoding="utf-8"
    )
    # A directory named _testtmp with a file inside it.
    testtmp_dir = tmp_path / "processed" / "_testtmp"
    testtmp_dir.mkdir(parents=True)
    (testtmp_dir / "inner.txt").write_text("scratch\n", encoding="utf-8")
    # A *file* named _testtmp (cannot share the processed/_testtmp path with
    # the directory above, so it lives under metadata/ here; the literal
    # processed/_testtmp file path is covered by the helper test below).
    (metadata / "_testtmp").write_text("scratch file\n", encoding="utf-8")
    # Positive control: a legitimate derived output is still discovered.
    dtm_path = tmp_path / "processed" / "terrain" / "dtm.tif"
    dtm_path.parent.mkdir(parents=True, exist_ok=True)
    dtm_path.write_bytes(b"synthetic-dtm-bytes-for-manifest-hashing")

    rc, out, err = _run(tmp_path)
    assert rc == 0, err
    report = json.loads(out)

    assert report["errors"] == []
    paths = [output["path"] for output in report["outputs"]]
    assert paths == ["processed/terrain/dtm.tif"]
    assert report["counts"] == {"inputs": 1, "outputs": 1}
    for excluded in (
        "processed/metadata/validation_report.json",
        "processed/metadata/validation_report.md",
        "processed/_testtmp/inner.txt",
        "processed/metadata/_testtmp",
    ):
        assert excluded not in paths
    # No reported output matches validation_report.* or sits under / is
    # named _testtmp, whatever its folder.
    for path in paths:
        parts = Path(path).parts
        assert not parts[-1].startswith("validation_report.")
        assert "_testtmp" not in parts
        assert parts[-1] != "_testtmp"


def test_is_skipped_output_helper_edges():
    # Literal file path processed/_testtmp (unreachable on disk at the same
    # time as the processed/_testtmp/ directory used above).
    assert manifest._is_skipped_output(Path("processed/_testtmp")) is True
    assert manifest._is_skipped_output(Path("processed/_testtmp/inner.txt")) is True
    assert manifest._is_skipped_output(Path("processed/metadata/_testtmp")) is True
    assert (
        manifest._is_skipped_output(Path("processed/metadata/validation_report.json"))
        is True
    )
    assert (
        manifest._is_skipped_output(Path("processed/metadata/validation_report.md"))
        is True
    )
    assert (
        manifest._is_skipped_output(Path("processed/terrain/validation_report.txt"))
        is True
    )
    # Ordinary derived outputs are not skipped.
    assert manifest._is_skipped_output(Path("processed/terrain/dtm.tif")) is False
    assert manifest._is_skipped_output(Path("processed/metadata/manifest.json")) is False


# ---------------------------------------------------------------------------
# 11. Auto-detected SHA256SUMS (raw/ and raw/elevation/, merged) when
#     --checksums is not given; UNCONFIRMED when neither file is present.
# ---------------------------------------------------------------------------


def test_autodetect_raw_sha256sums_by_basename(tmp_path):
    tile = _write_tile(tmp_path / "raw" / "laz", "tile")
    digest = "d" * 64
    sums = tmp_path / "raw" / "SHA256SUMS"
    sums.write_text(f"{digest}  {tile.name}\n", encoding="utf-8")
    assert not (tmp_path / "raw" / "elevation" / "SHA256SUMS").exists()

    # No --checksums: raw/SHA256SUMS is auto-detected, matched by basename.
    rc, out, err = _run(tmp_path)
    assert rc == 0, err
    report = json.loads(out)

    record = report["inputs"][0]
    assert record["tile_id"] == "tile"
    assert record["file"] == tile.name
    assert record["checksum_sha256"] == digest
    assert record["sha256"] == digest


def test_autodetect_merges_raw_and_elevation_sha256sums(tmp_path):
    tile_a = _write_tile(tmp_path / "raw" / "laz", "a")
    tile_b = _write_tile(tmp_path / "raw" / "laz", "b")
    digest_a = "a" * 64
    digest_b = "b" * 64
    (tmp_path / "raw" / "SHA256SUMS").write_text(
        f"{digest_a}  {tile_a.name}\n", encoding="utf-8"
    )
    elevation_sums = tmp_path / "raw" / "elevation" / "SHA256SUMS"
    elevation_sums.parent.mkdir(parents=True, exist_ok=True)
    elevation_sums.write_text(f"{digest_b}  {tile_b.name}\n", encoding="utf-8")

    # No --checksums: both candidate files are loaded and merged, so the
    # digest that only lives in raw/elevation/SHA256SUMS still resolves.
    rc, out, err = _run(tmp_path)
    assert rc == 0, err
    inputs = {tile["tile_id"]: tile for tile in json.loads(out)["inputs"]}

    assert inputs["a"]["checksum_sha256"] == digest_a
    assert inputs["a"]["sha256"] == digest_a
    assert inputs["b"]["checksum_sha256"] == digest_b
    assert inputs["b"]["sha256"] == digest_b


def test_merge_checksums_helper_combines_by_path_and_by_name():
    digest_a, digest_b, digest_e = "a" * 64, "b" * 64, "e" * 64
    left = {
        "by_path": {"raw/laz/a.laz": digest_a},
        "by_name": {"a.laz": digest_a},
    }
    right = {
        "by_path": {
            "laz/b.laz": digest_b,
            "elevation/dtm.tif": digest_e,
        },
        "by_name": {"b.laz": digest_b, "dtm.tif": digest_e},
    }

    merged = manifest._merge_checksums(left, right)

    assert merged == {
        "by_path": {
            "raw/laz/a.laz": digest_a,
            "laz/b.laz": digest_b,
            "elevation/dtm.tif": digest_e,
        },
        "by_name": {"a.laz": digest_a, "b.laz": digest_b, "dtm.tif": digest_e},
    }
    # The public alias merges identically.
    assert manifest.merge_checksums(left, right) == merged
    # Nothing to merge -> None (the manifest then reports UNCONFIRMED).
    assert manifest._merge_checksums() is None
    assert manifest._merge_checksums(None, None) is None
    assert manifest.merge_checksums(None) is None


def test_autodetect_checksums_absent_remains_unconfirmed(tmp_path):
    _write_tile(tmp_path / "raw" / "laz", "tile")
    assert not (tmp_path / "raw" / "SHA256SUMS").exists()
    assert not (tmp_path / "raw" / "elevation" / "SHA256SUMS").exists()

    rc, out, err = _run(tmp_path)
    assert rc == 0, err
    record = json.loads(out)["inputs"][0]

    assert record["checksum_sha256"] == "UNCONFIRMED"
    assert record["sha256"] == "UNCONFIRMED"

"""Deterministic spatial index over raw PNOA LAZ/LAS tiles (SPEC 9.7).

The index is a JSON document built from tile headers only by default: it lists
the stable tile id, relative path, bounds in the tile/target CRS, source CRS,
point count, acquisition metadata, checksum reference and vertical-reference
status for every raw tile.  No LAZ is copied, rewritten or read whole for a
checksum; the source files stay immutable (D-0012).

``--route GEOJSON`` adds route coverage (via ``inspect._route_coverage``) plus
``intersects_route_buffer`` on each record and ``intersecting_tile_ids`` in the
coverage object.  Coverage never guesses a tile CRS: missing/inconsistent tile
CRS fails with status 2 (D-0014).

Bulk point attributes (currently the class histogram) are only read unless
``--header-only`` is passed.  Output is deterministic: sorted tiles, stable
ids and ``json.dumps(sort_keys=True, indent=2)``.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, Iterable

import laspy

from . import inspect as _inspect

_CHUNK_SIZE = 1_000_000
_INDEX_FORMAT = "pnoa_tile_index_v1"
_UNCONFIRMED = "UNCONFIRMED"
_VERTICAL_NOTE = "header does not encode vertical CRS; do not infer"


def _usage() -> str:
    return (
        "usage: python -m pnoa_preprocessor.cli index "
        "[--out PATH] [--route GEOJSON] [--route-crs EPSG] "
        "[--tile-buffer-m METERS] [--checksums FILE] [--header-only] "
        "[tile-or-directory ...]\n"
        "  defaults to <data_root>/raw/laz/*.laz and *.las"
    )


def _parse_args(argv: list[str]) -> dict[str, Any] | None:
    """Parse the index CLI arguments; return ``None`` when help was requested."""
    options: dict[str, Any] = {
        "inputs": [],
        "out": None,
        "route": None,
        "route_crs": "EPSG:4326",
        "tile_buffer_m": None,
        "checksums": None,
        "header_only": False,
    }
    value_options = {
        "--out",
        "--route",
        "--route-crs",
        "--tile-buffer-m",
        "--checksums",
    }
    i = 0
    while i < len(argv):
        token = argv[i]
        if token in ("-h", "--help"):
            return None
        if token == "--header-only":
            options["header_only"] = True
            i += 1
            continue
        if token in value_options:
            if i + 1 >= len(argv):
                raise ValueError(f"{token} requires a value")
            options[token[2:].replace("-", "_")] = argv[i + 1]
            i += 2
            continue
        if token.startswith("--") and "=" in token:
            name, value = token.split("=", 1)
            if name not in value_options:
                raise ValueError(f"unknown option {name!r}")
            options[name[2:].replace("-", "_")] = value
            i += 1
            continue
        if token.startswith("-"):
            raise ValueError(f"unknown option {token!r}")
        options["inputs"].append(token)
        i += 1

    if options["tile_buffer_m"] is not None:
        tile_buffer_m = float(options["tile_buffer_m"])
        if tile_buffer_m < 0:
            raise ValueError("--tile-buffer-m must be >= 0")
        options["tile_buffer_m"] = tile_buffer_m
    return options


def _normalise_checksum_path(value: str) -> str:
    value = value.strip()
    if value.startswith("./"):
        value = value[2:]
    return value.replace("\\", "/")


def _load_checksums(path: Path) -> dict[str, dict[str, str]]:
    """Parse a ``sha256sum``-style file without ever hashing a LAZ file.

    Accepts ``<hash>  <filename>`` and ``<hash> *<filename>`` (binary marker),
    with a bare filename or a path.  Files are matched by relative path first,
    then by basename.
    """
    by_path: dict[str, str] = {}
    by_name: dict[str, str] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split(None, 1)
        if len(parts) != 2:
            continue
        digest, target = parts[0], parts[1].strip()
        if target.startswith("*"):
            target = target[1:]
        target = _normalise_checksum_path(target)
        if not target:
            continue
        by_path[target] = digest
        by_name.setdefault(Path(target).name, digest)
    return {"by_path": by_path, "by_name": by_name}


def _lookup_checksum(
    checksums: dict[str, dict[str, str]] | None, relative: str, filename: str
) -> str:
    if not checksums:
        return _UNCONFIRMED
    digest = checksums["by_path"].get(_normalise_checksum_path(relative))
    if digest is None:
        digest = checksums["by_name"].get(filename)
    return digest if digest else _UNCONFIRMED


def _header_text(header: Any, name: str) -> str:
    value = getattr(header, name, None)
    if value is None:
        return _UNCONFIRMED
    text = str(value).strip()
    return text or _UNCONFIRMED


def _header_vertical_crs(header: Any) -> str:
    """Return a header-declared vertical CRS string, else ``"unknown"``.

    Plain horizontal LAS CRS headers have no vertical component; only a
    compound/vertical CRS explicitly decoded from the header is reported.
    """
    try:
        crs = header.parse_crs()
    except Exception:  # malformed VLR/GeoTIFF keys are not a hard failure here
        return "unknown"
    if crs is None:
        return "unknown"
    try:
        if getattr(crs, "is_compound", False):
            for sub in crs.sub_crs_list:
                if getattr(sub, "is_vertical", False):
                    return sub.to_string()
        if getattr(crs, "is_vertical", False):
            return crs.to_string()
    except Exception:
        return "unknown"
    return "unknown"


def _classification_histogram(path: Path) -> dict[str, int]:
    """Accumulate the class histogram in chunks (never load the whole tile)."""
    histogram: dict[str, int] = {}
    with laspy.open(path) as reader:
        for chunk in reader.chunk_iterator(_CHUNK_SIZE):
            for code, count in _inspect._histogram(chunk.classification).items():
                histogram[code] = histogram.get(code, 0) + count
    return dict(sorted(histogram.items(), key=lambda kv: int(kv[0])))


def _index_tile(
    path: Path,
    root: Path,
    vertical_status: str,
    checksums: dict[str, dict[str, str]] | None,
    header_only: bool,
) -> dict[str, Any]:
    with laspy.open(path) as reader:
        header = reader.header
        names = set(header.point_format.dimension_names)
        has_classification = "classification" in names

    crs_string, crs_source = _inspect._decode_crs(header)
    # Bounds are header coordinates in the source CRS; never invent a CRS
    # (D-0014) -- an unconfirmed source CRS stays UNCONFIRMED, never the
    # configured target CRS.
    bounds_crs = _UNCONFIRMED if crs_string == _UNCONFIRMED else crs_string
    try:
        relative = str(path.relative_to(root))
    except ValueError:
        relative = str(path)

    if header_only or not has_classification:
        class_histogram: dict[str, int] | None = None
    else:
        class_histogram = _classification_histogram(path)

    min_x, min_y, min_z = (float(v) for v in header.mins[:3])
    max_x, max_y, max_z = (float(v) for v in header.maxs[:3])
    return {
        "tile_id": path.stem,
        "file": path.name,
        "relative_path": relative,
        "bounds": {
            "min_x": min_x,
            "min_y": min_y,
            "min_z": min_z,
            "max_x": max_x,
            "max_y": max_y,
            "max_z": max_z,
        },
        "bounds_crs": bounds_crs,
        "source_crs": crs_string,
        "crs_source": crs_source,
        "point_count": int(header.point_count),
        "class_histogram": class_histogram,
        "acquisition_source_metadata": {
            "las_version": str(header.version),
            "point_format": int(header.point_format.id),
            "creation_date": _inspect._creation_date(header),
            "generating_software": _header_text(header, "generating_software"),
            "system_identifier": _header_text(header, "system_identifier"),
            "gps_time_present": "gps_time" in names,
            "rgb_present": {"red", "green", "blue"}.issubset(names),
            "nir_present": "nir" in names,
        },
        "checksum_sha256": _lookup_checksum(checksums, relative, path.name),
        "vertical_reference_status": {
            "configured": vertical_status,
            "header_vertical_crs": _header_vertical_crs(header),
            "note": _VERTICAL_NOTE,
        },
    }


def _aggregate(records: list[dict[str, Any]]) -> dict[str, Any]:
    union: dict[str, float] | None = None
    if records:
        union = {
            "min_x": min(record["bounds"]["min_x"] for record in records),
            "min_y": min(record["bounds"]["min_y"] for record in records),
            "min_z": min(record["bounds"]["min_z"] for record in records),
            "max_x": max(record["bounds"]["max_x"] for record in records),
            "max_y": max(record["bounds"]["max_y"] for record in records),
            "max_z": max(record["bounds"]["max_z"] for record in records),
        }

    all_crs = [record["source_crs"] for record in records]
    confirmed = sorted({crs for crs in all_crs if crs != _UNCONFIRMED})
    missing = [record["file"] for record in records if record["source_crs"] == _UNCONFIRMED]
    return {
        "tile_count": len(records),
        "total_points": sum(record["point_count"] for record in records),
        "union_bounds": union,
        "crs": {
            "distinct": sorted(set(all_crs)),
            "confirmed": confirmed,
            "agree": len(confirmed) <= 1,
            "missing_or_unknown": missing,
        },
    }


def _apply_route(
    records: list[dict[str, Any]],
    route_path: Path,
    route_crs: str,
    buffer_m: float,
) -> dict[str, Any]:
    """Reuse ``inspect._route_coverage`` and add tile-id level selection."""
    adapter: Iterable[dict[str, Any]] = (
        {
            "file": record["file"],
            "crs": record["source_crs"],
            "bounds": record["bounds"],
        }
        for record in records
    )
    coverage = _inspect._route_coverage(route_path, route_crs, list(adapter), buffer_m)
    buffered = coverage["buffered_bbox"]

    intersecting_ids: list[str] = []
    for record in records:
        bounds = record["bounds"]
        intersects = not (
            bounds["max_x"] < buffered["min_x"]
            or bounds["min_x"] > buffered["max_x"]
            or bounds["max_y"] < buffered["min_y"]
            or bounds["min_y"] > buffered["max_y"]
        )
        record["intersects_route_buffer"] = intersects
        if intersects:
            intersecting_ids.append(record["tile_id"])
    coverage["intersecting_tile_ids"] = intersecting_ids
    return coverage


def run(root: Path, config: dict, argv: list[str]) -> int:
    """Build the raw-tile index under ``root`` and emit JSON to stdout/--out."""
    root = Path(root).expanduser()
    try:
        parsed = _parse_args(list(argv))
    except ValueError as exc:
        print(f"pnoa_preprocessor index: {exc}", file=sys.stderr)
        return 2
    if parsed is None:
        print(_usage())
        return 0

    dataset = config.get("dataset") or {}
    vertical_status = dataset.get("vertical_reference_status") or _UNCONFIRMED

    tile_buffer_m = parsed["tile_buffer_m"]
    if tile_buffer_m is None:
        tile_buffer_m = float(((config.get("pilot") or {}).get("tile_buffer_m", 100)))

    checksums: dict[str, dict[str, str]] | None = None
    if parsed["checksums"] is not None:
        checksum_path = Path(parsed["checksums"]).expanduser()
        if not checksum_path.is_file():
            print(
                f"pnoa_preprocessor index: checksums file not found: {checksum_path}",
                file=sys.stderr,
            )
            return 2
        try:
            checksums = _load_checksums(checksum_path)
        except OSError as exc:
            print(
                f"pnoa_preprocessor index: cannot read checksums {checksum_path}: {exc}",
                file=sys.stderr,
            )
            return 2

    default_dir = root / "raw" / "laz"
    inputs = parsed["inputs"]
    if not inputs and not default_dir.is_dir():
        print(
            f"pnoa_preprocessor index: raw tile directory not found: {default_dir}",
            file=sys.stderr,
        )
        return 2

    paths = _inspect._iter_tiles(inputs, default_dir)
    if not paths:
        where = ", ".join(inputs) if inputs else str(default_dir)
        print(
            f"pnoa_preprocessor index: no .laz/.las tiles found in {where}",
            file=sys.stderr,
        )
        return 2

    records: list[dict[str, Any]] = []
    errors: list[dict[str, str]] = []
    for path in paths:
        try:
            records.append(
                _index_tile(
                    path,
                    root,
                    vertical_status,
                    checksums,
                    bool(parsed["header_only"]),
                )
            )
        except Exception as exc:  # name the tile; keep indexing the rest
            errors.append({"file": path.name, "error": str(exc)})
            print(f"pnoa_preprocessor index: {path.name}: {exc}", file=sys.stderr)

    report: dict[str, Any] = {
        "format": _INDEX_FORMAT,
        "root": str(root),
        "raw_dir": str(default_dir),
        **_aggregate(records),
        "route_coverage": None,
        "tiles": records,
    }

    if parsed["route"] is not None:
        try:
            report["route_coverage"] = _apply_route(
                records,
                Path(parsed["route"]).expanduser(),
                parsed["route_crs"],
                tile_buffer_m,
            )
        except ValueError as exc:
            print(f"pnoa_preprocessor index: {exc}", file=sys.stderr)
            return 2

    if errors:
        report["errors"] = errors

    payload = json.dumps(report, indent=2, sort_keys=True)
    if parsed["out"] is not None:
        out_path = Path(parsed["out"]).expanduser()
        try:
            out_path.parent.mkdir(parents=True, exist_ok=True)
            out_path.write_text(payload + "\n", encoding="utf-8")
        except OSError as exc:
            print(
                f"pnoa_preprocessor index: cannot write {out_path}: {exc}",
                file=sys.stderr,
            )
            return 2

    print(payload)
    return 1 if errors else 0

"""Inspect raw PNOA LAZ/LAS tiles (SPEC 9.1).

The command never writes to the data root: it opens each tile read-only and
emits one JSON report (per-tile records plus an aggregate summary) to stdout.
Histograms are accumulated in chunks so a directory of tiles never has to fit
in memory.  A tile whose header carries no usable CRS is reported as the
literal ``UNCONFIRMED``; no EPSG code is inferred.

With ``--route GEOJSON`` the report also carries a ``coverage`` object (keys:
``route_file``, ``route_crs``, ``tile_crs``, ``route_bbox``,
``route_buffer_m``, ``buffered_bbox``, ``intersecting_tiles``,
``intersecting_tile_count``, ``tile_union_bounds``, ``covered``, ``gaps_m``).
``--route-crs`` defaults to ``EPSG:4326``; ``--tile-buffer-m`` defaults to the
config ``pilot.tile_buffer_m`` (100 m).  Coverage never guesses a tile CRS: if
the tiles carry no confirmed, consistent CRS the command fails with status 2.
Without ``--route`` the ``coverage`` key is absent.
"""

from __future__ import annotations

import glob as glob_module
import json
import sys
from pathlib import Path
from typing import Any, Iterable

import laspy
import numpy as np
from pyproj import Transformer

_TILE_SUFFIXES = {".laz", ".las"}
_DEFAULT_CHUNK_SIZE = 1_000_000
_DENSITY_METHOD = (
    "point_count / ((max_x - min_x) * (max_y - min_y)); "
    "estimate only, edge effects ignored"
)


def _usage() -> str:
    return (
        "usage: python -m pnoa_preprocessor.cli inspect "
        "[--chunk-size N] [--route GEOJSON] [--route-crs EPSG] "
        "[--tile-buffer-m METERS] [tile-or-directory ...]\n"
        "  defaults to <data_root>/raw/laz/*.laz and *.las"
    )


def _parse_args(
    argv: list[str],
) -> tuple[list[str], int, str | None, str, float | None] | None:
    """Return (inputs, chunk_size, route_path, route_crs, tile_buffer_m).

    Returns None when help was requested.  ``route_path`` is None when
    ``--route`` is absent; ``tile_buffer_m`` is None when the caller should use
    the config default.
    """
    inputs: list[str] = []
    chunk_size = _DEFAULT_CHUNK_SIZE
    route_path: str | None = None
    route_crs = "EPSG:4326"
    tile_buffer_m: float | None = None
    i = 0
    while i < len(argv):
        token = argv[i]
        if token in ("-h", "--help"):
            return None
        if token in ("--chunk-size", "--route", "--route-crs", "--tile-buffer-m"):
            if i + 1 >= len(argv):
                raise ValueError(f"{token} requires a value")
            value = argv[i + 1]
            i += 2
        elif token.startswith("--chunk-size="):
            token, value = "--chunk-size", token.split("=", 1)[1]
            i += 1
        elif token.startswith("--route="):
            token, value = "--route", token.split("=", 1)[1]
            i += 1
        elif token.startswith("--route-crs="):
            token, value = "--route-crs", token.split("=", 1)[1]
            i += 1
        elif token.startswith("--tile-buffer-m="):
            token, value = "--tile-buffer-m", token.split("=", 1)[1]
            i += 1
        elif token.startswith("-"):
            raise ValueError(f"unknown option {token!r}")
        else:
            inputs.append(token)
            i += 1
            continue

        if token == "--chunk-size":
            chunk_size = int(value)
        elif token == "--route":
            route_path = value
        elif token == "--route-crs":
            route_crs = value
        else:  # --tile-buffer-m
            tile_buffer_m = float(value)

    if chunk_size <= 0:
        raise ValueError("--chunk-size must be greater than zero")
    return inputs, chunk_size, route_path, route_crs, tile_buffer_m


def _iter_tiles(inputs: Iterable[str], default_dir: Path) -> list[Path]:
    """Expand directories/globs into a de-duplicated, sorted tile list."""
    found: list[Path] = []
    seen: set[Path] = set()

    def add(path: Path) -> None:
        resolved = path.expanduser()
        if resolved.suffix.lower() not in _TILE_SUFFIXES or not resolved.is_file():
            return
        if resolved not in seen:
            seen.add(resolved)
            found.append(resolved)

    candidates = list(inputs) or [str(default_dir)]
    for raw in candidates:
        path = Path(raw).expanduser()
        if path.is_dir():
            for child in sorted(path.iterdir(), key=lambda p: p.name.lower()):
                add(child)
        elif any(char in raw for char in "*?["):
            for match in sorted(glob_module.glob(raw), key=lambda p: p.lower()):
                add(Path(match))
        else:
            add(path)
    return found


def _decode_crs(header: Any) -> tuple[str, str]:
    """Return (crs_string, source) from header WKT/GeoTIFF keys.

    ``source`` is ``"header"`` when pyproj decoded a CRS and ``"none"`` when
    the header carries nothing usable; the caller reports ``UNCONFIRMED``.
    """
    try:
        crs = header.parse_crs()
    except Exception:  # malformed VLR/GeoTIFF keys are not a hard failure here
        return "UNCONFIRMED", "none"
    if crs is None:
        return "UNCONFIRMED", "none"
    return crs.to_string(), "header"


def _creation_date(header: Any) -> str:
    """Return ISO date from the LAS header, or ``UNCONFIRMED`` when absent."""
    for attr in ("creation_date", "date"):
        try:
            value = getattr(header, attr, None)
        except Exception:
            value = None
        isoformat = getattr(value, "isoformat", None)
        if callable(isoformat):
            try:
                return isoformat()
            except Exception:
                continue
    return "UNCONFIRMED"


def _histogram(values: np.ndarray) -> dict[str, int]:
    codes, counts = np.unique(values, return_counts=True)
    return {str(int(code)): int(count) for code, count in zip(codes, counts)}


def _quantiles(hist: np.ndarray) -> dict[str, int | None]:
    cumulative = np.cumsum(hist)
    total = int(cumulative[-1]) if cumulative.size else 0
    if total == 0:
        return {"p01": None, "p50": None, "p99": None}

    def at(fraction: float) -> int:
        target = min(total - 1, int(fraction * total))
        return int(np.searchsorted(cumulative, target + 1))

    non_zero = np.nonzero(hist)[0]
    return {
        "min": int(non_zero[0]) if non_zero.size else None,
        "max": int(non_zero[-1]) if non_zero.size else None,
        "p01": at(0.01),
        "p50": at(0.50),
        "p99": at(0.99),
    }


def _inspect_tile(path: Path, root: Path, chunk_size: int) -> dict[str, Any]:
    classification: dict[str, int] = {}
    returns: dict[str, int] = {}
    intensity_hist = np.zeros(65536, dtype=np.int64)
    gps_time_min: float | None = None
    gps_time_max: float | None = None

    with laspy.open(path) as reader:
        header = reader.header
        names = set(header.point_format.dimension_names)
        for chunk in reader.chunk_iterator(chunk_size):
            for code, count in _histogram(chunk.classification).items():
                classification[code] = classification.get(code, 0) + count
            for code, count in _histogram(chunk.return_number).items():
                returns[code] = returns.get(code, 0) + count
            if "intensity" in names:
                intensity_hist += np.bincount(
                    chunk.intensity, minlength=intensity_hist.size
                )
            if "gps_time" in names:
                chunk_gps = np.asarray(chunk.gps_time)
                if chunk_gps.size:
                    chunk_min = float(np.min(chunk_gps))
                    chunk_max = float(np.max(chunk_gps))
                    gps_time_min = (
                        chunk_min if gps_time_min is None else min(gps_time_min, chunk_min)
                    )
                    gps_time_max = (
                        chunk_max if gps_time_max is None else max(gps_time_max, chunk_max)
                    )

    crs_string, crs_source = _decode_crs(header)
    try:
        relative = str(path.relative_to(root))
    except ValueError:
        relative = str(path)

    min_x, min_y, min_z = (float(v) for v in header.mins[:3])
    max_x, max_y, max_z = (float(v) for v in header.maxs[:3])
    width = max_x - min_x
    height = max_y - min_y
    footprint = width * height
    density = header.point_count / footprint if footprint > 0 else None

    return {
        "file": path.name,
        "relative_path": relative,
        "point_count": int(header.point_count),
        "las_version": str(header.version),
        "point_format": int(header.point_format.id),
        "creation_date": _creation_date(header),
        "scales": [float(v) for v in header.scales[:3]],
        "offsets": [float(v) for v in header.offsets[:3]],
        "bounds": {
            "min_x": min_x,
            "min_y": min_y,
            "min_z": min_z,
            "max_x": max_x,
            "max_y": max_y,
            "max_z": max_z,
        },
        "crs": crs_string,
        "crs_source": crs_source,
        "classification_histogram": dict(sorted(classification.items(), key=lambda kv: int(kv[0]))),
        "return_number_histogram": dict(sorted(returns.items(), key=lambda kv: int(kv[0]))),
        "intensity": _quantiles(intensity_hist) if "intensity" in names else None,
        "gps_time_present": "gps_time" in names,
        "gps_time_min": gps_time_min if gps_time_min is not None else "UNCONFIRMED",
        "gps_time_max": gps_time_max if gps_time_max is not None else "UNCONFIRMED",
        "rgb_present": {"red", "green", "blue"}.issubset(names),
        "nir_present": "nir" in names,
        "density_estimate_points_per_m2": round(density, 6) if density is not None else None,
        "density_method": _DENSITY_METHOD,
    }


def _aggregate(tiles: list[dict[str, Any]], errors: list[dict[str, str]]) -> dict[str, Any]:
    total_points = sum(tile["point_count"] for tile in tiles)
    union: dict[str, float] | None = None
    if tiles:
        union = {
            "min_x": min(tile["bounds"]["min_x"] for tile in tiles),
            "min_y": min(tile["bounds"]["min_y"] for tile in tiles),
            "min_z": min(tile["bounds"]["min_z"] for tile in tiles),
            "max_x": max(tile["bounds"]["max_x"] for tile in tiles),
            "max_y": max(tile["bounds"]["max_y"] for tile in tiles),
            "max_z": max(tile["bounds"]["max_z"] for tile in tiles),
        }

    all_crs = [tile["crs"] for tile in tiles]
    confirmed = sorted({crs for crs in all_crs if crs != "UNCONFIRMED"})
    missing = [tile["file"] for tile in tiles if tile["crs"] == "UNCONFIRMED"]
    return {
        "file_count": len(tiles),
        "total_points": total_points,
        "union_bounds": union,
        "crs": {
            "distinct": sorted(set(all_crs)),
            "confirmed": confirmed,
            "agree": len(confirmed) <= 1,
            "missing_or_unknown": missing,
        },
        "errors": errors,
    }


def _route_coords(doc: Any) -> list[tuple[float, float]]:
    """Extract (x, y) pairs from a GeoJSON route document.

    Accepts FeatureCollection, Feature, LineString, MultiLineString and nested
    GeometryCollections.  Raises ``ValueError`` for anything else.
    """
    coords: list[tuple[float, float]] = []

    def add_line(line: Any) -> None:
        for point in line:
            coords.append((float(point[0]), float(point[1])))

    def add_geometry(geometry: Any) -> None:
        if not isinstance(geometry, dict):
            raise ValueError("route GeoJSON geometry is not an object")
        kind = geometry.get("type")
        raw = geometry.get("coordinates")
        if kind == "LineString":
            add_line(raw or [])
        elif kind == "MultiLineString":
            for line in raw or []:
                add_line(line)
        elif kind == "GeometryCollection":
            for child in geometry.get("geometries") or []:
                add_geometry(child)
        else:
            raise ValueError(
                f"unsupported route geometry {kind!r}; "
                "expected LineString or MultiLineString"
            )

    if not isinstance(doc, dict):
        raise ValueError("route GeoJSON must be a JSON object")
    top = doc.get("type")
    if top == "FeatureCollection":
        for feature in doc.get("features") or []:
            add_geometry((feature or {}).get("geometry"))
    elif top == "Feature":
        add_geometry(doc.get("geometry"))
    else:
        add_geometry(doc)
    if not coords:
        raise ValueError("route GeoJSON has no LineString coordinates")
    return coords


def _bbox(values: Iterable[float]) -> dict[str, float]:
    min_x, min_y, max_x, max_y = values
    return {"min_x": min_x, "min_y": min_y, "max_x": max_x, "max_y": max_y}


def _route_coverage(
    route_path: Path,
    route_crs: str,
    tiles: list[dict[str, Any]],
    buffer_m: float,
) -> dict[str, Any]:
    """Compute route coverage against the inspected tiles in their CRS.

    ``gaps_m`` reports, per side, how far the union of intersecting tiles falls
    short of the buffered route bbox (0 when that side is covered).  With no
    intersecting tiles the whole buffered width/height is reported as the gap
    on every side.
    """
    try:
        doc = json.loads(route_path.read_text(encoding="utf-8"))
    except OSError as exc:
        raise ValueError(f"cannot read route file {route_path}: {exc}") from exc
    except json.JSONDecodeError as exc:
        raise ValueError(
            f"route file {route_path} is not valid JSON: {exc}"
        ) from exc
    coords = _route_coords(doc)

    crs_values = {tile["crs"] for tile in tiles}
    if not tiles:
        raise ValueError("cannot compute route coverage: no tiles inspected")
    if "UNCONFIRMED" in crs_values or len(crs_values) != 1:
        raise ValueError(
            "cannot compute route coverage: tile CRS missing/UNCONFIRMED or "
            "inconsistent (do not assume EPSG:25830)"
        )
    tile_crs = next(iter(crs_values))

    try:
        transformer = Transformer.from_crs(route_crs, tile_crs, always_xy=True)
        xs, ys = transformer.transform(
            [point[0] for point in coords], [point[1] for point in coords]
        )
    except Exception as exc:  # pyproj raises several unrelated error types
        raise ValueError(
            f"cannot transform route from {route_crs} to {tile_crs}: {exc}"
        ) from exc

    min_x, min_y = float(min(xs)), float(min(ys))
    max_x, max_y = float(max(xs)), float(max(ys))
    buf_min_x, buf_min_y = min_x - buffer_m, min_y - buffer_m
    buf_max_x, buf_max_y = max_x + buffer_m, max_y + buffer_m

    intersecting: list[str] = []
    union: list[float] | None = None
    for tile in tiles:
        bounds = tile["bounds"]
        t_min_x = bounds["min_x"]
        t_min_y = bounds["min_y"]
        t_max_x = bounds["max_x"]
        t_max_y = bounds["max_y"]
        intersects = not (
            t_max_x < buf_min_x
            or t_min_x > buf_max_x
            or t_max_y < buf_min_y
            or t_min_y > buf_max_y
        )
        if not intersects:
            continue
        intersecting.append(tile["file"])
        if union is None:
            union = [t_min_x, t_min_y, t_max_x, t_max_y]
        else:
            union = [
                min(union[0], t_min_x),
                min(union[1], t_min_y),
                max(union[2], t_max_x),
                max(union[3], t_max_y),
            ]

    if union is None:
        width = buf_max_x - buf_min_x
        height = buf_max_y - buf_min_y
        covered = False
        gaps = {"west": width, "south": height, "east": width, "north": height}
    else:
        covered = (
            union[0] <= buf_min_x
            and union[1] <= buf_min_y
            and union[2] >= buf_max_x
            and union[3] >= buf_max_y
        )
        gaps = {
            "west": max(0.0, union[0] - buf_min_x),
            "south": max(0.0, union[1] - buf_min_y),
            "east": max(0.0, buf_max_x - union[2]),
            "north": max(0.0, buf_max_y - union[3]),
        }

    return {
        "route_file": route_path.name,
        "route_crs": route_crs,
        "tile_crs": tile_crs,
        "route_bbox": _bbox([min_x, min_y, max_x, max_y]),
        "route_buffer_m": float(buffer_m),
        "buffered_bbox": _bbox([buf_min_x, buf_min_y, buf_max_x, buf_max_y]),
        "intersecting_tiles": intersecting,
        "intersecting_tile_count": len(intersecting),
        "tile_union_bounds": (
            _bbox(union) if union is not None else None
        ),
        "covered": covered,
        "gaps_m": {key: round(value, 3) for key, value in gaps.items()},
    }


def run(root: Path, config: dict, argv: list[str]) -> int:
    """Inspect raw tiles under ``root`` and print a JSON report to stdout."""
    root = Path(root).expanduser()
    try:
        parsed = _parse_args(list(argv))
    except ValueError as exc:
        print(f"pnoa_preprocessor inspect: {exc}", file=sys.stderr)
        return 2
    if parsed is None:
        print(_usage())
        return 0
    inputs, chunk_size, route_path, route_crs, tile_buffer_m = parsed
    if tile_buffer_m is None:
        tile_buffer_m = float(
            ((config.get("pilot") or {}).get("tile_buffer_m", 100))
        )

    default_dir = root / "raw" / "laz"
    if not inputs and not default_dir.is_dir():
        print(
            f"pnoa_preprocessor inspect: raw tile directory not found: {default_dir}",
            file=sys.stderr,
        )
        return 2

    paths = _iter_tiles(inputs, default_dir)
    if not paths:
        where = ", ".join(inputs) if inputs else str(default_dir)
        print(
            f"pnoa_preprocessor inspect: no .laz/.las tiles found in {where}",
            file=sys.stderr,
        )
        return 2

    tiles: list[dict[str, Any]] = []
    errors: list[dict[str, str]] = []
    for path in paths:
        try:
            tiles.append(_inspect_tile(path, root, chunk_size))
        except Exception as exc:  # name the tile and keep inspecting the rest
            errors.append({"file": path.name, "error": str(exc)})
            print(f"pnoa_preprocessor inspect: {path.name}: {exc}", file=sys.stderr)

    report = {
        "root": str(root),
        "raw_dir": str(default_dir),
        **_aggregate(tiles, errors),
        "tiles": tiles,
    }
    if route_path is not None:
        try:
            report["coverage"] = _route_coverage(
                Path(route_path).expanduser(), route_crs, tiles, tile_buffer_m
            )
        except ValueError as exc:
            print(f"pnoa_preprocessor inspect: {exc}", file=sys.stderr)
            return 2
    print(json.dumps(report, indent=2, sort_keys=True))
    return 1 if errors else 0

"""Generate a DTM from PNOA ground-classified returns (SPEC 5, 9.4).

Only class-2 ground points (config ``processing.ground_class_codes``) are used;
the source classification is never rewritten or silently corrected.  The DTM is
built window by window with an edge margin so an 80M-point corridor is never
loaded at once.  Resolution is chosen from measured per-tile ground density:
0.5 m only when every tile carries at least one ground point per 0.25 m^2 cell
(>= 4 ground points/m^2), otherwise the 1.0 m fallback; data is never upsampled.

TIN/linear and IDW interpolation are both implemented and compared on a held-out
random sample (RMSE / MAE / bias / max absolute error, sample sizes, seed and a
recommendation).  The comparison is recorded in the sidecar metadata.

Heights are preserved exactly as stored (orthometric metres, EGM2008-REDNAP per
D-0032); no geoid/ellipsoid transform is applied.  The horizontal CRS is taken
from the tile headers only and must resolve to EPSG:25830; a missing,
inconsistent or non-25830 CRS is an error, never a guess.
"""

from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path
from typing import Any, Iterable, Sequence

import numpy as np

from . import inspect as _inspect

_DEFAULT_CHUNK_SIZE = 1_000_000
_GROUND_CLASSES = (2,)
_NODATA = -9999.0
_DTYPE = "float32"
_HORIZONTAL_CRS = "EPSG:25830"
_DEFAULT_WINDOW_CELLS = 512
_DEFAULT_MARGIN_CELLS = 32
_DEFAULT_IDW_POWER = 2.0
_DEFAULT_IDW_K = 12
_DEFAULT_COMPARE_MAX_POINTS = 100_000
_DEFAULT_HOLDOUT_FRACTION = 0.2
_DEFAULT_SEED = 0

# Exact vertical-reference block mandated by T-21 (D-0032).  Never broaden it.
VERTICAL_REFERENCE: dict[str, Any] = {
    "status": "verified",
    "method": "spec-established",
    "description": (
        "Orthometric heights (cotas ortometricas), geoid EGM2008-REDNAP "
        "(EGM08 adapted to Spain, IGN). Established from governing PNOA-LiDAR "
        "3rd-coverage (AND 2024, NPC02) product specification; NOT encoded in "
        "LAS/LAZ header/VLR/WKT and NOT independently benchmark-measured in "
        "this repo."
    ),
    "geoid_model": "EGM2008-REDNAP",
    "datum_kind": "orthometric",
    "source_crs_horizontal": "EPSG:25830",
    "source_vertical_crs_in_file": None,
    "transformation": None,
    "z_unit": "m",
    "z_values_preserved": True,
    "caveats": [
        "No vertical CRS/compound CRS/geoid VLR or WKT vertical component "
        "present in source LAZ headers (D-0032/T-08).",
        "No per-tile geoid grid artifact bundled; no geoid/ellipsoid transform "
        "applied; Z preserved as source orthometric metres.",
        "Independent Z-vs-benchmark consistency check pending (T-15, SPEC "
        "4.2/15) against official CNIG orthometric MDT/geodetic vertex; until "
        "T-15 passes, do not claim benchmark-validated vertical accuracy.",
    ],
    "source_decision": "D-0032",
    "source_spec": (
        "IGN/CNIG Especificaciones tecnicas clasificacion datos LiDAR 3a "
        "cobertura v260320 (2026-03-20) sec. 1.c-1.d; PNOA-LiDAR "
        "especificaciones tecnicas (geoide EGM08, alturas ortometricas); CNIG "
        "descarga 3a cobertura (alturas ortometricas)."
    ),
}

_VERTICAL_TAG_NOTE = (
    "Orthometric EGM2008-REDNAP heights, spec-established (D-0032); Z values "
    "preserved, no transform applied. Full provenance in the sidecar JSON."
)


def _progress(message: str) -> None:
    """Optional progress line on stderr (set PNOA_DTM_PROGRESS=1 to enable)."""
    if os.environ.get("PNOA_DTM_PROGRESS"):
        print(f"[dtm] {message}", file=sys.stderr, flush=True)


def _usage() -> str:
    return (
        "usage: python -m pnoa_preprocessor.cli dtm "
        "[--out PATH] [--resolution 0.5|1.0] [--method idw|linear] "
        "[--compare-methods] [--window-cells N] [--margin-cells N] "
        "[--ground-class N ...] [--chunk-size N] [--idw-power F] [--idw-k N] "
        "[--max-gap-m F] [--seed N] [--holdout-fraction F] [--jobs N] "
        "[tile-or-directory ...]\n"
        "  --jobs N (default 1; 0/negative uses CPU count)\n"
        "  defaults to <data_root>/raw/laz/*.laz and *.las, out "
        "<data_root>/processed/terrain/dtm.tif"
    )


def _parse_args(argv: list[str]) -> dict[str, Any] | None:
    """Parse the DTM CLI; return ``None`` when help was requested."""
    options: dict[str, Any] = {
        "inputs": [],
        "out": None,
        "resolution": None,
        "method": None,
        "compare_methods": False,
        "window_cells": _DEFAULT_WINDOW_CELLS,
        "margin_cells": _DEFAULT_MARGIN_CELLS,
        "ground_classes": [],
        "chunk_size": _DEFAULT_CHUNK_SIZE,
        "idw_power": _DEFAULT_IDW_POWER,
        "idw_k": _DEFAULT_IDW_K,
        "max_gap_m": None,
        "seed": _DEFAULT_SEED,
        "holdout_fraction": _DEFAULT_HOLDOUT_FRACTION,
        "jobs": 1,
    }
    value_options = {
        "--out",
        "--resolution",
        "--method",
        "--window-cells",
        "--margin-cells",
        "--ground-class",
        "--chunk-size",
        "--idw-power",
        "--idw-k",
        "--max-gap-m",
        "--seed",
        "--holdout-fraction",
        "--jobs",
    }
    key_for = lambda token: token[2:].replace("-", "_")  # noqa: E731
    i = 0
    while i < len(argv):
        token = argv[i]
        if token in ("-h", "--help"):
            return None
        if token == "--compare-methods":
            options["compare_methods"] = True
            i += 1
            continue
        if token in value_options:
            if i + 1 >= len(argv):
                raise ValueError(f"{token} requires a value")
            value = argv[i + 1]
            i += 2
        elif token.startswith("--") and "=" in token:
            token, value = token.split("=", 1)
            if token not in value_options:
                raise ValueError(f"unknown option {token!r}")
            i += 1
        elif token.startswith("-"):
            raise ValueError(f"unknown option {token!r}")
        else:
            options["inputs"].append(token)
            i += 1
            continue

        key = key_for(token)
        if key == "ground_class":
            options["ground_classes"].append(int(value))
        elif key == "window_cells":
            options["window_cells"] = int(value)
        elif key == "margin_cells":
            options["margin_cells"] = int(value)
        elif key == "chunk_size":
            options["chunk_size"] = int(value)
        elif key == "idw_k":
            options["idw_k"] = int(value)
        elif key == "seed":
            options["seed"] = int(value)
        elif key == "jobs":
            options["jobs"] = int(value)
        else:  # --out, --resolution, --method, --idw-power, --max-gap-m, --holdout-fraction
            options[key] = value

    if options["resolution"] is not None:
        options["resolution"] = float(options["resolution"])
        if options["resolution"] <= 0:
            raise ValueError("--resolution must be greater than zero")
    if options["method"] is not None and options["method"] not in ("idw", "linear"):
        raise ValueError("--method must be 'idw' or 'linear'")
    if options["window_cells"] <= 0:
        raise ValueError("--window-cells must be greater than zero")
    if options["margin_cells"] < 0:
        raise ValueError("--margin-cells must be >= 0")
    if options["chunk_size"] <= 0:
        raise ValueError("--chunk-size must be greater than zero")
    if options["idw_power"] <= 0:
        raise ValueError("--idw-power must be greater than zero")
    if options["idw_k"] <= 0:
        raise ValueError("--idw-k must be greater than zero")
    if options["max_gap_m"] is not None:
        options["max_gap_m"] = float(options["max_gap_m"])
        if options["max_gap_m"] < 0:
            raise ValueError("--max-gap-m must be >= 0")
    options["idw_power"] = float(options["idw_power"])
    options["holdout_fraction"] = float(options["holdout_fraction"])
    if not 0.0 < options["holdout_fraction"] < 0.9:
        raise ValueError("--holdout-fraction must be between 0 and 0.9")
    return options


# ---------------------------------------------------------------------------
# Tile headers and CRS
# ---------------------------------------------------------------------------


def _tile_infos(paths: Iterable[Path]) -> list[dict[str, Any]]:
    """Read tile headers once: path, CRS string, bounds and point count."""
    import laspy

    infos: list[dict[str, Any]] = []
    for path in paths:
        with laspy.open(path) as reader:
            header = reader.header
            crs_string, crs_source = _inspect._decode_crs(header)
            min_x, min_y, min_z = (float(v) for v in header.mins[:3])
            max_x, max_y, max_z = (float(v) for v in header.maxs[:3])
            infos.append(
                {
                    "path": Path(path),
                    "file": Path(path).name,
                    "crs": crs_string,
                    "crs_source": crs_source,
                    "point_count": int(header.point_count),
                    "bounds": {
                        "min_x": min_x,
                        "min_y": min_y,
                        "min_z": min_z,
                        "max_x": max_x,
                        "max_y": max_y,
                        "max_z": max_z,
                    },
                }
            )
    return infos


def _validate_horizontal_crs(infos: Sequence[dict[str, Any]]) -> str:
    """Return EPSG:25830 or raise when the header CRS is missing/inconsistent."""
    if not infos:
        raise ValueError("no tiles supplied")
    crs_set = {info["crs"] for info in infos}
    missing = sorted(info["file"] for info in infos if info["crs"] == "UNCONFIRMED")
    if missing:
        raise ValueError(
            "tile CRS missing/UNCONFIRMED in header (never guessed): "
            + ", ".join(missing)
        )
    if len(crs_set) != 1:
        raise ValueError(
            "inconsistent tile CRS in headers: " + ", ".join(sorted(crs_set))
        )
    crs_string = next(iter(crs_set))
    try:
        from pyproj import CRS

        crs = CRS.from_user_input(crs_string)
    except Exception as exc:  # pyproj error types are unrelated
        raise ValueError(f"cannot decode tile CRS {crs_string!r}: {exc}") from exc
    if getattr(crs, "is_compound", False) or getattr(crs, "is_vertical", False):
        raise ValueError(
            f"tile CRS {crs_string!r} carries a vertical component; DTM expects "
            "horizontal EPSG:25830 only"
        )
    epsg = crs.to_epsg()
    if epsg != 25830:
        raise ValueError(
            f"tile CRS is {crs_string!r} (EPSG:{epsg}); DTM requires EPSG:25830 "
            "and never reprojects"
        )
    return _HORIZONTAL_CRS


def _union_bounds(infos: Sequence[dict[str, Any]]) -> dict[str, float]:
    return {
        "min_x": min(info["bounds"]["min_x"] for info in infos),
        "min_y": min(info["bounds"]["min_y"] for info in infos),
        "min_z": min(info["bounds"]["min_z"] for info in infos),
        "max_x": max(info["bounds"]["max_x"] for info in infos),
        "max_y": max(info["bounds"]["max_y"] for info in infos),
        "max_z": max(info["bounds"]["max_z"] for info in infos),
    }


# ---------------------------------------------------------------------------
# Resolution policy
# ---------------------------------------------------------------------------


def choose_resolution(
    paths: Iterable[Path],
    ground_classes: Iterable[int] = _GROUND_CLASSES,
    target_resolution_m: float = 0.5,
    fallback_resolution_m: float = 1.0,
    chunk_size: int = _DEFAULT_CHUNK_SIZE,
) -> tuple[float, dict[str, Any]]:
    """Choose one DTM resolution from measured per-tile ground density.

    A tile supports the target resolution when it has at least one ground point
    per target cell, i.e. ``ground_density >= 1 / target_resolution_m**2``
    (4 pts/m^2 for 0.5 m).  The target is used only when *every* tile supports
    it; otherwise the fallback is used.  No tile is ever resampled upward.
    """
    import laspy

    if target_resolution_m <= 0 or fallback_resolution_m <= 0:
        raise ValueError("DTM resolutions must be greater than zero")
    if fallback_resolution_m < target_resolution_m:
        raise ValueError("fallback resolution must not be finer than the target")
    codes = np.asarray(sorted({int(code) for code in ground_classes}), dtype=np.uint8)
    if codes.size == 0:
        raise ValueError("at least one ground class code is required")
    required_density = 1.0 / (float(target_resolution_m) ** 2)
    required_fallback_density = 1.0 / (float(fallback_resolution_m) ** 2)

    tiles: list[dict[str, Any]] = []
    all_support = True
    all_support_fallback = True
    for path in paths:
        ground_count = 0
        with laspy.open(path) as reader:
            header = reader.header
            for chunk in reader.chunk_iterator(chunk_size):
                ground_count += int(
                    np.count_nonzero(np.isin(chunk.classification, codes))
                )
            min_x, min_y = float(header.mins[0]), float(header.mins[1])
            max_x, max_y = float(header.maxs[0]), float(header.maxs[1])
        area = max(0.0, max_x - min_x) * max(0.0, max_y - min_y)
        density = ground_count / area if area > 0 else 0.0
        supports = area > 0.0 and ground_count > 0 and density >= required_density
        supports_fallback = (
            area > 0.0
            and ground_count > 0
            and density >= required_fallback_density
        )
        all_support = all_support and supports
        all_support_fallback = all_support_fallback and supports_fallback
        tiles.append(
            {
                "file": Path(path).name,
                "point_count": int(header.point_count),
                "ground_point_count": int(ground_count),
                "tile_area_m2": round(float(area), 6),
                "ground_density_per_m2": round(float(density), 6),
                "required_density_per_m2": round(float(required_density), 6),
                "required_fallback_density_per_m2": round(
                    float(required_fallback_density), 6
                ),
                "supports_target_resolution": bool(supports),
                "supports_fallback_resolution": bool(supports_fallback),
                "supported_resolution_m": (
                    float(target_resolution_m) if supports else float(fallback_resolution_m)
                ),
                "reason": (
                    f"ground density {density:.3f} pts/m2 "
                    f"{'>=' if supports else '<'} required {required_density:.3f} "
                    f"pts/m2 for {target_resolution_m:g} m"
                ),
            }
        )

    chosen = float(target_resolution_m) if all_support else float(fallback_resolution_m)
    limiting = [tile["file"] for tile in tiles if not tile["supports_target_resolution"]]
    decisions = {
        "rule": (
            "0.5 m only if EVERY tile has >= 1 ground point per 0.25 m^2 cell "
            "(>= 4 ground pts/m2); otherwise the 1.0 m fallback; no upsampling"
        ),
        "target_resolution_m": float(target_resolution_m),
        "fallback_resolution_m": float(fallback_resolution_m),
        "required_density_per_m2": round(float(required_density), 6),
        "required_fallback_density_per_m2": round(
            float(required_fallback_density), 6
        ),
        "all_tiles_support_target": bool(all_support),
        "all_tiles_support_fallback": bool(all_support_fallback),
        "chosen_resolution_m": chosen,
        "per_tile": tiles,
        "limiting_tiles": limiting,
        "reason": (
            f"every tile supports {target_resolution_m:g} m"
            if all_support
            else f"{len(limiting)} tile(s) do not support {target_resolution_m:g} m; "
            f"using {fallback_resolution_m:g} m fallback (no upsampling)"
        ),
        "tiles": tiles,
    }
    return chosen, decisions


# ---------------------------------------------------------------------------
# Ground point access
# ---------------------------------------------------------------------------


def _read_ground_points(
    infos: Sequence[dict[str, Any]],
    codes: np.ndarray,
    bbox: dict[str, float],
    chunk_size: int,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Return ground points (x, y, z) inside a bbox, streamed in chunks."""
    import laspy

    xs: list[np.ndarray] = []
    ys: list[np.ndarray] = []
    zs: list[np.ndarray] = []
    for info in infos:
        b = info["bounds"]
        if (
            b["max_x"] < bbox["min_x"]
            or b["min_x"] > bbox["max_x"]
            or b["max_y"] < bbox["min_y"]
            or b["min_y"] > bbox["max_y"]
        ):
            continue
        with laspy.open(info["path"]) as reader:
            for chunk in reader.chunk_iterator(chunk_size):
                in_class = np.isin(chunk.classification, codes)
                if not in_class.any():
                    continue
                x = np.asarray(chunk.x)[in_class]
                y = np.asarray(chunk.y)[in_class]
                z = np.asarray(chunk.z)[in_class]
                inside = (
                    (x >= bbox["min_x"])
                    & (x <= bbox["max_x"])
                    & (y >= bbox["min_y"])
                    & (y <= bbox["max_y"])
                )
                if inside.any():
                    xs.append(x[inside])
                    ys.append(y[inside])
                    zs.append(z[inside])
    if not xs:
        empty = np.empty(0, dtype=float)
        return empty, empty, empty
    return (
        np.concatenate(xs),
        np.concatenate(ys),
        np.concatenate(zs),
    )


def _sample_ground_points(
    paths: Iterable[Path],
    ground_classes: Iterable[int],
    total_ground: int,
    max_points: int,
    seed: int,
    chunk_size: int,
) -> np.ndarray:
    """Uniform stride sample of ground points for the held-out comparison."""
    import laspy

    if total_ground <= 0 or max_points <= 0:
        return np.empty((0, 3), dtype=float)
    codes = np.asarray(sorted({int(code) for code in ground_classes}), dtype=np.uint8)
    stride = max(1, int(total_ground) // int(max_points))
    rng = np.random.default_rng(int(seed))
    offset = int(rng.integers(0, stride))

    paths = list(paths)
    collected: list[np.ndarray] = []
    seen = 0
    for path in paths:
        with laspy.open(path) as reader:
            for chunk in reader.chunk_iterator(chunk_size):
                in_class = np.isin(chunk.classification, codes)
                if not in_class.any():
                    continue
                x = np.asarray(chunk.x)[in_class]
                y = np.asarray(chunk.y)[in_class]
                z = np.asarray(chunk.z)[in_class]
                global_index = np.arange(seen, seen + x.size)
                select = ((global_index - offset) % stride) == 0
                if select.any():
                    collected.append(np.column_stack((x[select], y[select], z[select])))
                seen += int(x.size)
    if not collected:
        return np.empty((0, 3), dtype=float)
    return np.concatenate(collected, axis=0)


# ---------------------------------------------------------------------------
# Interpolation and measured comparison
# ---------------------------------------------------------------------------


def _idw_interpolate(
    train_xy: np.ndarray,
    train_z: np.ndarray,
    query_xy: np.ndarray,
    power: float = _DEFAULT_IDW_POWER,
    k: int = _DEFAULT_IDW_K,
    max_gap_m: float | None = None,
) -> np.ndarray:
    """Inverse-distance weighted interpolation with an optional gap guard."""
    from scipy.spatial import cKDTree

    train_xy = np.asarray(train_xy, dtype=float)
    train_z = np.asarray(train_z, dtype=float)
    query_xy = np.asarray(query_xy, dtype=float)
    prediction = np.full(len(query_xy), np.nan, dtype=float)
    if len(train_xy) == 0 or len(query_xy) == 0:
        return prediction

    tree = cKDTree(train_xy)
    kk = int(max(1, min(int(k), len(train_xy))))
    distances, indices = tree.query(query_xy, k=kk)
    distances = np.asarray(distances, dtype=float)
    indices = np.asarray(indices)
    if distances.ndim == 1:
        distances = distances[:, None]
        indices = indices[:, None]

    exact = distances == 0.0
    has_exact = exact.any(axis=1)
    weights = np.where(exact, 0.0, 1.0 / np.power(distances, power))
    if has_exact.any():
        weights[has_exact] = exact[has_exact].astype(float)
    total = weights.sum(axis=1)
    values = np.sum(weights * train_z[indices], axis=1)
    valid = total > 0
    prediction[valid] = values[valid] / total[valid]

    if max_gap_m is not None:
        prediction[distances[:, 0] > float(max_gap_m)] = np.nan
    return prediction


def _linear_interpolate(
    train_xy: np.ndarray,
    train_z: np.ndarray,
    query_xy: np.ndarray,
) -> np.ndarray:
    """TIN / linear interpolation; outside the convex hull returns NaN."""
    from scipy.interpolate import LinearNDInterpolator

    train_xy = np.asarray(train_xy, dtype=float)
    train_z = np.asarray(train_z, dtype=float)
    query_xy = np.asarray(query_xy, dtype=float)
    prediction = np.full(len(query_xy), np.nan, dtype=float)
    if len(train_xy) < 3 or len(query_xy) == 0:
        return prediction

    unique_xy, first = np.unique(train_xy, axis=0, return_index=True)
    unique_z = train_z[first]
    if len(unique_xy) < 3:
        return prediction
    try:
        interpolator = LinearNDInterpolator(unique_xy, unique_z, fill_value=np.nan)
        values = interpolator(query_xy)
    except Exception:  # degenerate/collinear samples -> no linear surface
        return prediction
    return np.asarray(values, dtype=float)


def _residual_stats(predicted: np.ndarray, truth: np.ndarray) -> dict[str, Any]:
    predicted = np.asarray(predicted, dtype=float)
    truth = np.asarray(truth, dtype=float)
    finite = np.isfinite(predicted)
    sample_n = int(np.count_nonzero(finite))
    if sample_n == 0:
        return {
            "sample_n": 0,
            "coverage_fraction": 0.0,
            "rmse": None,
            "mae": None,
            "bias": None,
            "max_abs_err": None,
        }
    residual = predicted[finite] - truth[finite]
    return {
        "sample_n": sample_n,
        "coverage_fraction": round(sample_n / truth.size, 6) if truth.size else 0.0,
        "rmse": round(float(np.sqrt(np.mean(residual**2))), 6),
        "mae": round(float(np.mean(np.abs(residual))), 6),
        "bias": round(float(np.mean(residual)), 6),
        "max_abs_err": round(float(np.max(np.abs(residual))), 6),
    }


def _compare_methods(
    x: np.ndarray,
    y: np.ndarray | None = None,
    z: np.ndarray | None = None,
    seed: int = _DEFAULT_SEED,
    holdout_fraction: float = _DEFAULT_HOLDOUT_FRACTION,
    idw_power: float = _DEFAULT_IDW_POWER,
    idw_k: int = _DEFAULT_IDW_K,
) -> dict[str, Any]:
    """Measure IDW vs TIN/linear on a deterministic held-out sample.

    ``x`` may be an ``(n, 3)`` array of ``(x, y, z)``; otherwise pass ``x``, ``y``
    and ``z`` separately.
    """
    if y is None and z is None:
        points = np.asarray(x, dtype=float)
        if points.ndim != 2 or points.shape[1] < 3:
            raise ValueError("_compare_methods expects an (n, 3) array or x, y, z")
        x, y, z = points[:, 0], points[:, 1], points[:, 2]
    if y is None or z is None:
        raise ValueError("_compare_methods needs x, y and z")
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    z = np.asarray(z, dtype=float)
    n = min(x.size, y.size, z.size)
    result: dict[str, Any] = {
        "status": "ok",
        "seed": int(seed),
        "holdout_fraction": float(holdout_fraction),
        "sample_n": int(n),
        "train_n": 0,
        "test_n": 0,
        "idw": _residual_stats(np.empty(0), np.empty(0)),
        "linear": _residual_stats(np.empty(0), np.empty(0)),
        "recommendation": "unavailable",
        "reason": "not enough ground samples",
        "idw_params": {"power": float(idw_power), "k": int(idw_k)},
        "linear_params": {"interpolator": "scipy.interpolate.LinearNDInterpolator"},
    }
    if n < 4:
        result["status"] = "insufficient_samples"
        return result

    rng = np.random.default_rng(int(seed))
    order = rng.permutation(n)
    n_test = max(1, int(round(n * float(holdout_fraction))))
    n_test = min(n_test, n - 3)
    n_train = n - n_test
    train_index = order[:n_train]
    test_index = order[n_train : n_train + n_test]

    train_xy = np.column_stack((x[train_index], y[train_index]))
    train_z = z[train_index]
    test_xy = np.column_stack((x[test_index], y[test_index]))
    test_z = z[test_index]

    idw_pred = _idw_interpolate(
        train_xy, train_z, test_xy, power=idw_power, k=idw_k
    )
    linear_pred = _linear_interpolate(train_xy, train_z, test_xy)

    idw_stats = _residual_stats(idw_pred, test_z)
    linear_stats = _residual_stats(linear_pred, test_z)
    result.update(
        {
            "train_n": int(n_train),
            "test_n": int(n_test),
            "idw": idw_stats,
            "linear": linear_stats,
        }
    )

    min_coverage = max(3, int(0.5 * n_test))
    candidates: list[tuple[float, str]] = []
    for name, stats in (("idw", idw_stats), ("linear", linear_stats)):
        if stats["sample_n"] >= min_coverage and stats["rmse"] is not None:
            candidates.append((float(stats["rmse"]), name))
    if candidates:
        best_rmse, best_name = min(candidates)
        result["recommendation"] = best_name
        result["reason"] = (
            f"lowest held-out RMSE {best_rmse:.4f} m "
            f"(coverage >= {min_coverage}/{n_test} test points)"
        )
    else:
        result["recommendation"] = "unavailable"
        result["reason"] = (
            "neither method produced enough finite held-out predictions "
            f"(required >= {min_coverage}/{n_test})"
        )
    return result


# ---------------------------------------------------------------------------
# Raster generation
# ---------------------------------------------------------------------------


def _software_versions() -> dict[str, str]:
    from importlib import metadata

    versions: dict[str, str] = {"python": sys.version.split()[0]}
    for name in ("numpy", "scipy", "rasterio", "laspy", "pnoa-preprocessor"):
        try:
            versions[name] = metadata.version(name)
        except Exception:
            versions[name] = "UNCONFIRMED"
    return versions


def _process_one_window(
    min_x: float,
    min_y: float,
    max_x: float,
    max_y: float,
    resolution: float,
    row_off: int,
    col_off: int,
    window_h: int,
    window_w: int,
    margin_cells: int,
    infos: Sequence[dict[str, Any]],
    ground_codes: np.ndarray,
    chunk_size: int,
    method: str,
    idw_power: float,
    idw_k: int,
    effective_gap_m: float | None,
) -> dict[str, Any]:
    """Process one DTM window without touching the destination raster.

    Reads ground points in the (margin-expanded) window bbox via
    ``_read_ground_points``, interpolates cell-centre values, and returns the
    float32 output block plus deterministic per-window statistics. The caller
    is responsible for writing ``output`` and aggregating stats in row-major
    order, which keeps multi-threaded runs byte-identical to sequential ones.
    """
    core_min_x = min_x + col_off * resolution
    core_max_x = min_x + (col_off + window_w) * resolution
    core_max_y = max_y - row_off * resolution
    core_min_y = max_y - (row_off + window_h) * resolution

    margin = margin_cells * resolution
    read_bbox = {
        "min_x": max(min_x, core_min_x - margin),
        "min_y": max(min_y, core_min_y - margin),
        "max_x": min(max_x, core_max_x + margin),
        "max_y": min(max_y, core_max_y + margin),
    }
    xs, ys, zs = _read_ground_points(infos, ground_codes, read_bbox, chunk_size)
    ground_points_considered = int(zs.size)
    windows_without_ground = 1 if zs.size == 0 else 0

    cols = np.arange(col_off, col_off + window_w)
    rows = np.arange(row_off, row_off + window_h)
    query_x = min_x + (cols + 0.5) * resolution
    query_y = max_y - (rows + 0.5) * resolution
    grid_x, grid_y = np.meshgrid(query_x, query_y)
    query_xy = np.column_stack((grid_x.ravel(), grid_y.ravel()))

    if zs.size == 0:
        prediction = np.full(query_xy.shape[0], np.nan, dtype=float)
    elif method == "linear":
        prediction = _linear_interpolate(np.column_stack((xs, ys)), zs, query_xy)
    else:
        prediction = _idw_interpolate(
            np.column_stack((xs, ys)),
            zs,
            query_xy,
            power=idw_power,
            k=idw_k,
            max_gap_m=effective_gap_m,
        )

    block = prediction.reshape(window_h, window_w)
    finite = np.isfinite(block)
    valid_count = int(np.count_nonzero(finite))
    z_sum = 0.0
    z_sumsq = 0.0
    z_min: float | None = None
    z_max: float | None = None
    if valid_count:
        values = block[finite].astype(float)
        z_sum = float(values.sum())
        z_sumsq = float((values * values).sum())
        z_min = float(values.min())
        z_max = float(values.max())
    output = np.where(finite, block, _NODATA).astype(np.float32)
    return {
        "row_off": int(row_off),
        "col_off": int(col_off),
        "window_h": int(window_h),
        "window_w": int(window_w),
        "output": output,
        "ground_points_considered": ground_points_considered,
        "windows_without_ground": windows_without_ground,
        "valid_count": valid_count,
        "z_sum": float(z_sum),
        "z_sumsq": float(z_sumsq),
        "z_min": z_min,
        "z_max": z_max,
    }


def generate_dtm(
    paths: Sequence[Path],
    out_path: str | Path,
    resolution: float = 0.5,
    method: str = "idw",
    ground_classes: Iterable[int] = _GROUND_CLASSES,
    window_cells: int = _DEFAULT_WINDOW_CELLS,
    margin_cells: int = _DEFAULT_MARGIN_CELLS,
    chunk_size: int = _DEFAULT_CHUNK_SIZE,
    max_gap_m: float | None = None,
    idw_power: float = _DEFAULT_IDW_POWER,
    idw_k: int = _DEFAULT_IDW_K,
    tile_infos: Sequence[dict[str, Any]] | None = None,
    jobs: int = 1,
) -> dict[str, Any]:
    """Build a tiled float32 GeoTIFF DTM window by window with an edge margin."""
    import rasterio
    from rasterio.transform import from_origin
    from rasterio.windows import Window

    if method not in ("idw", "linear"):
        raise ValueError("method must be 'idw' or 'linear'")
    resolution = float(resolution)
    if resolution <= 0:
        raise ValueError("resolution must be greater than zero")
    # Default void guard: do not let IDW bridge gaps larger than ~10 cells.
    # ``--max-gap-m 0`` explicitly disables the guard (linear is hull-limited).
    if method == "idw":
        if max_gap_m is None:
            effective_gap_m: float | None = 10.0 * resolution
        elif max_gap_m <= 0:
            effective_gap_m = None
        else:
            effective_gap_m = float(max_gap_m)
    else:
        effective_gap_m = None
    ground_codes = np.asarray(
        sorted({int(code) for code in ground_classes}), dtype=np.uint8
    )
    if ground_codes.size == 0:
        raise ValueError("at least one ground class code is required")

    infos = list(tile_infos) if tile_infos is not None else _tile_infos(paths)
    if not infos:
        raise ValueError("no tiles supplied")
    # CRS is read from the headers only; missing/inconsistent/non-25830 is an
    # error here too, so direct/API callers never get a guessed EPSG:25830.
    horizontal_crs = _validate_horizontal_crs(infos)
    union = _union_bounds(infos)
    min_x, min_y = union["min_x"], union["min_y"]
    max_x, max_y = union["max_x"], union["max_y"]
    width = int(np.ceil((max_x - min_x) / resolution))
    height = int(np.ceil((max_y - min_y) / resolution))
    if width <= 0 or height <= 0:
        raise ValueError("DTM extent is empty after applying tile bounds")

    out_path = Path(out_path).expanduser()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    sidecar_name = out_path.name + ".json"
    transform = from_origin(min_x, max_y, resolution, resolution)

    cells_valid = 0
    window_count = 0
    windows_without_ground = 0
    ground_points_considered = 0
    z_sum = 0.0
    z_sumsq = 0.0
    z_min: float | None = None
    z_max: float | None = None

    profile = {
        "driver": "GTiff",
        "dtype": _DTYPE,
        "nodata": _NODATA,
        "width": width,
        "height": height,
        "count": 1,
        "crs": horizontal_crs,
        "transform": transform,
        "tiled": True,
        "blockxsize": 256,
        "blockysize": 256,
        "compress": "deflate",
        "predictor": 3,
        "BIGTIFF": "IF_SAFER",
    }

    # Atomic write: build into a .partial file and rename only on success, so
    # an interrupted or killed run never leaves a truncated dtm.tif behind.
    partial_path = out_path.with_name(out_path.name + ".partial")
    partial_path.unlink(missing_ok=True)
    started = time.monotonic()
    try:
        with rasterio.open(partial_path, "w", **profile) as dst:
            dst.update_tags(
                VERTICAL_REFERENCE_STATUS="verified",
                VERTICAL_REFERENCE_SIDECAR=sidecar_name,
                VERTICAL_REFERENCE_NOTE=_VERTICAL_TAG_NOTE,
                SOURCE_DECISION="D-0032",
                DTM_METHOD=method,
                DTM_RESOLUTION_M=f"{resolution:g}",
                GROUND_CLASS_CODES=",".join(str(int(c)) for c in ground_codes),
            )

            window_specs: list[tuple[int, int, int, int]] = []
            for row_off in range(0, height, window_cells):
                window_h = min(window_cells, height - row_off)
                for col_off in range(0, width, window_cells):
                    window_w = min(window_cells, width - col_off)
                    window_specs.append((row_off, col_off, window_h, window_w))

            effective_jobs = int(jobs)
            if effective_jobs <= 0:
                effective_jobs = int(os.cpu_count() or 1)
            effective_jobs = max(1, min(effective_jobs, len(window_specs)))

            if effective_jobs > 1:
                import multiprocessing
                from collections import deque
                from concurrent.futures import ProcessPoolExecutor

                # Processes, not threads: the TIN build (qhull) holds the GIL, so
                # threads gave no speed-up.  'spawn' gives each worker a clean
                # interpreter (no inherited GDAL/rasterio state); a worker that
                # dies raises BrokenProcessPool instead of hanging the run.
                _progress(f"{len(window_specs)} windows, {effective_jobs} worker processes")
                with ProcessPoolExecutor(
                    max_workers=effective_jobs,
                    mp_context=multiprocessing.get_context("spawn"),
                ) as executor:
                    # All windows are queued up front so no worker idles behind a
                    # slow window (each result is one small float32 block).
                    # Futures are consumed in submission (row-major) order, so
                    # writes/stats stay byte-identical to sequential.
                    futures: deque[Any] = deque()

                    def _submit(spec: tuple[int, int, int, int]) -> None:
                        futures.append(
                            executor.submit(
                                _process_one_window,
                                min_x=min_x,
                                min_y=min_y,
                                max_x=max_x,
                                max_y=max_y,
                                resolution=resolution,
                                row_off=spec[0],
                                col_off=spec[1],
                                window_h=spec[2],
                                window_w=spec[3],
                                margin_cells=margin_cells,
                                infos=infos,
                                ground_codes=ground_codes,
                                chunk_size=chunk_size,
                                method=method,
                                idw_power=idw_power,
                                idw_k=idw_k,
                                effective_gap_m=effective_gap_m,
                            )
                        )

                    for spec in window_specs:
                        _submit(spec)

                    for index in range(len(window_specs)):
                        result = futures.popleft().result()
                        window_count += 1
                        _progress(
                            f"window {window_count}/{len(window_specs)} "
                            f"({result['ground_points_considered']} ground pts, "
                            f"{time.monotonic() - started:.0f} s elapsed)"
                        )
                        ground_points_considered += int(result["ground_points_considered"])
                        windows_without_ground += int(result["windows_without_ground"])
                        cells_valid += int(result["valid_count"])
                        z_sum += float(result["z_sum"])
                        z_sumsq += float(result["z_sumsq"])
                        if result["z_min"] is not None:
                            block_min = float(result["z_min"])
                            z_min = block_min if z_min is None else min(z_min, block_min)
                        if result["z_max"] is not None:
                            block_max = float(result["z_max"])
                            z_max = block_max if z_max is None else max(z_max, block_max)
                        dst.write(
                            result["output"],
                            1,
                            window=Window(
                                result["col_off"],
                                result["row_off"],
                                result["window_w"],
                                result["window_h"],
                            ),
                        )
            else:
                for spec in window_specs:
                    result = _process_one_window(
                        min_x=min_x,
                        min_y=min_y,
                        max_x=max_x,
                        max_y=max_y,
                        resolution=resolution,
                        row_off=spec[0],
                        col_off=spec[1],
                        window_h=spec[2],
                        window_w=spec[3],
                        margin_cells=margin_cells,
                        infos=infos,
                        ground_codes=ground_codes,
                        chunk_size=chunk_size,
                        method=method,
                        idw_power=idw_power,
                        idw_k=idw_k,
                        effective_gap_m=effective_gap_m,
                    )
                    window_count += 1
                    _progress(
                        f"window {window_count}/{len(window_specs)} "
                        f"({result['ground_points_considered']} ground pts, "
                        f"{time.monotonic() - started:.0f} s elapsed)"
                    )
                    ground_points_considered += int(result["ground_points_considered"])
                    windows_without_ground += int(result["windows_without_ground"])
                    cells_valid += int(result["valid_count"])
                    z_sum += float(result["z_sum"])
                    z_sumsq += float(result["z_sumsq"])
                    if result["z_min"] is not None:
                        block_min = float(result["z_min"])
                        z_min = block_min if z_min is None else min(z_min, block_min)
                    if result["z_max"] is not None:
                        block_max = float(result["z_max"])
                        z_max = block_max if z_max is None else max(z_max, block_max)
                    dst.write(
                        result["output"],
                        1,
                        window=Window(
                            result["col_off"],
                            result["row_off"],
                            result["window_w"],
                            result["window_h"],
                        ),
                    )

    except BaseException:
        partial_path.unlink(missing_ok=True)
        raise

    cells_total = width * height
    z_mean = z_sum / cells_valid if cells_valid else None
    z_std = (
        float(np.sqrt(max(0.0, z_sumsq / cells_valid - z_mean * z_mean)))
        if cells_valid and z_mean is not None
        else None
    )

    if cells_valid == 0:
        try:
            partial_path.unlink(missing_ok=True)
        except OSError:
            pass
        raise ValueError(
            "no ground points found in the DTM extent; refusing to keep an "
            "empty raster"
        )

    os.replace(partial_path, out_path)
    _progress(f"done in {time.monotonic() - started:.0f} s -> {out_path}")

    return {
        "format": "pnoa_dtm_v1",
        "command": "dtm",
        "method": method,
        "resolution_m": resolution,
        "resampling": "none (solution built directly at the chosen resolution)",
        "crs": {
            "horizontal": horizontal_crs,
            "source": "tile header",
            "vertical_component_in_raster": None,
            "note": "GeoTIFF carries horizontal EPSG:25830 only; vertical reference "
            "is recorded in tags and this sidecar, not as a GRID vertical CRS.",
        },
        "vertical_reference": VERTICAL_REFERENCE,
        "source": {
            "type": "ground_returns",
            "ground_class_codes": [int(c) for c in ground_codes],
            "reclassification": "none",
            "fallback_source": None,
            "official_pnoa_mdt_used": False,
        },
        "nodata": _NODATA,
        "dtype": _DTYPE,
        "storage": {
            "driver": "GTiff",
            "tiled": True,
            "blockxsize": 256,
            "blockysize": 256,
            "compress": "deflate",
            "predictor": 3,
        },
        "grid": {
            "resolution_m": resolution,
            "width": width,
            "height": height,
            "transform": [float(transform.a), float(transform.b), float(transform.c),
                          float(transform.d), float(transform.e), float(transform.f)],
            "pixel_registration": "upper-left pixel corner; values sampled at cell centres",
        },
        "bounds": {
            "min_x": min_x,
            "min_y": min_y,
            "max_x": max_x,
            "max_y": max_y,
            "min_z": z_min,
            "max_z": z_max,
        },
        "counts": {
            "ground_points_considered_with_margin_overlap": ground_points_considered,
            "cells_total": cells_total,
            "cells_valid": cells_valid,
            "cells_nodata": cells_total - cells_valid,
            "windows": window_count,
            "windows_without_ground_points": windows_without_ground,
            "z_min": z_min,
            "z_max": z_max,
            "z_mean": round(float(z_mean), 6) if z_mean is not None else None,
            "z_std": round(float(z_std), 6) if z_std is not None else None,
        },
        "interpolation": {
            "method": method,
            "window_cells": int(window_cells),
            "margin_cells": int(margin_cells),
            "edge_margin_m": float(margin_cells * resolution),
            "chunk_size": int(chunk_size),
            "jobs": int(effective_jobs),
            "parallelism": "processes (spawn)" if effective_jobs > 1 else "sequential",
            "idw_power": float(idw_power),
            "idw_k": int(idw_k),
            "max_gap_m": effective_gap_m,
            "max_gap_policy": (
                "disabled: IDW may extrapolate within the window; linear is "
                "hull-limited"
                if effective_gap_m is None
                else f"cells whose nearest ground point is farther than "
                f"{effective_gap_m:g} m are NoData (no bridging of large voids)"
            ),
            "void_policy": "NoData outside the linear hull or with no source points; "
            "no bridging of large voids, no interpolation across gaps",
        },
        "inputs": [
            {
                "file": info["file"],
                "path": str(info["path"]),
                "point_count": info["point_count"],
                "crs": info["crs"],
                "crs_source": info["crs_source"],
                "bounds": info["bounds"],
            }
            for info in infos
        ],
        "source_tile_ids": [Path(info["file"]).stem for info in infos],
        "software": _software_versions(),
        "vertical_reference_status": "verified",
        "source_decision": "D-0032",
        "sidecar": sidecar_name,
        "raster": str(out_path),
    }


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


def run(root: Path, config: dict, argv: list[str]) -> int:
    """CLI entry point: choose resolution, compare methods, write DTM + sidecar."""
    root = Path(root).expanduser()
    try:
        parsed = _parse_args(list(argv))
    except ValueError as exc:
        print(f"pnoa_preprocessor dtm: {exc}", file=sys.stderr)
        return 2
    if parsed is None:
        print(_usage())
        return 0

    processing = config.get("processing") or {}
    target = float(processing.get("target_dtm_resolution_m", 0.5))
    fallback = float(processing.get("fallback_dtm_resolution_m", 1.0))
    config_classes = processing.get("ground_class_codes") or [2]
    ground_classes = (
        parsed["ground_classes"]
        if parsed["ground_classes"]
        else [int(code) for code in config_classes]
    )
    chunk_size = int(parsed["chunk_size"])

    inputs = parsed["inputs"]
    default_dir = root / "raw" / "laz"
    if not inputs and not default_dir.is_dir():
        print(
            f"pnoa_preprocessor dtm: raw tile directory not found: {default_dir}",
            file=sys.stderr,
        )
        return 2
    paths = _inspect._iter_tiles(inputs, default_dir)
    if not paths:
        where = ", ".join(inputs) if inputs else str(default_dir)
        print(
            f"pnoa_preprocessor dtm: no .laz/.las tiles found in {where}",
            file=sys.stderr,
        )
        return 2

    try:
        infos = _tile_infos(paths)
        _validate_horizontal_crs(infos)
        chosen, decisions = choose_resolution(
            paths,
            ground_classes=ground_classes,
            target_resolution_m=target,
            fallback_resolution_m=fallback,
            chunk_size=chunk_size,
        )

        requested = parsed["resolution"]
        if requested is not None:
            allowed = (target, fallback)
            if not any(abs(requested - value) < 1e-9 for value in allowed):
                raise ValueError(
                    f"--resolution must be the configured target ({target:g} m) "
                    f"or fallback ({fallback:g} m), got {requested:g} m"
                )
            if requested < chosen - 1e-9:
                raise ValueError(
                    f"requested {requested:g} m is finer than the supported "
                    f"{chosen:g} m; refusing to upsample"
                )
        resolution = float(requested) if requested is not None else chosen

        total_ground = sum(
            int(tile["ground_point_count"]) for tile in decisions["tiles"]
        )
        comparison: dict[str, Any] | None = None
        if total_ground > 0:
            sample = _sample_ground_points(
                paths,
                ground_classes,
                total_ground,
                _DEFAULT_COMPARE_MAX_POINTS,
                int(parsed["seed"]),
                chunk_size,
            )
            if sample.size:
                comparison = _compare_methods(
                    sample[:, 0],
                    sample[:, 1],
                    sample[:, 2],
                    seed=int(parsed["seed"]),
                    holdout_fraction=float(parsed["holdout_fraction"]),
                    idw_power=float(parsed["idw_power"]),
                    idw_k=int(parsed["idw_k"]),
                )

        method_requested = parsed["method"]
        if method_requested is not None:
            method = method_requested
        elif (
            parsed["compare_methods"]
            and comparison is not None
            and comparison.get("recommendation") in ("idw", "linear")
        ):
            method = comparison["recommendation"]
        else:
            method = "idw"

        out_path = (
            Path(parsed["out"]).expanduser()
            if parsed["out"] is not None
            else root / "processed" / "terrain" / "dtm.tif"
        )
        meta = generate_dtm(
            paths,
            out_path,
            resolution=resolution,
            method=method,
            ground_classes=ground_classes,
            window_cells=int(parsed["window_cells"]),
            margin_cells=int(parsed["margin_cells"]),
            chunk_size=chunk_size,
            max_gap_m=parsed["max_gap_m"],
            idw_power=float(parsed["idw_power"]),
            idw_k=int(parsed["idw_k"]),
            tile_infos=infos,
            jobs=int(parsed["jobs"]),
        )
        meta["resolution_decisions"] = decisions
        meta["comparison"] = comparison
        meta["method_requested"] = method_requested
        meta["compare_methods"] = bool(parsed["compare_methods"])
        meta["requested_resolution_m"] = requested
        meta["root"] = str(root)

        sidecar = Path(str(out_path) + ".json")
        payload = json.dumps(meta, indent=2, sort_keys=True, allow_nan=False)
        partial_sidecar = sidecar.with_name(sidecar.name + ".partial")
        partial_sidecar.write_text(payload + "\n", encoding="utf-8")
        os.replace(partial_sidecar, sidecar)
        print(payload)
        return 0
    except ValueError as exc:
        print(f"pnoa_preprocessor dtm: {exc}", file=sys.stderr)
        return 2
    except Exception as exc:  # runtime failure: name it, never fake success
        print(f"pnoa_preprocessor dtm: {exc}", file=sys.stderr)
        return 1

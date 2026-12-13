"""Seam check for a DTM (SPEC 14/15; T-15b)."""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path
from typing import Any

_FORMAT = "pnoa_seams_v1"


def _usage() -> str:
    return (
        "usage: python -m pnoa_preprocessor.cli seams "
        "[--dtm PATH] [--window-cells N] [--tile-size-m M] [--out PATH]\n"
    )


def _parse_args(argv):
    options = {
        "dtm": None, "window_cells": 512, "tile_size_m": 1000.0, "out": None,
    }
    value_options = {"--dtm", "--window-cells", "--tile-size-m", "--out"}
    i = 0
    while i < len(argv):
        token = argv[i]
        if token in ("-h", "--help"):
            return None
        if token in value_options:
            if i + 1 >= len(argv):
                raise ValueError(f"{token} requires a value")
            key = token[2:].replace("-", "_")
            options[key] = argv[i + 1]
            i += 2
            continue
        if token.startswith("--") and "=" in token:
            name, value = token.split("=", 1)
            if name not in value_options:
                raise ValueError(f"unknown option {name!r}")
            key = name[2:].replace("-", "_")
            options[key] = value
            i += 1
            continue
        if token.startswith("-"):
            raise ValueError(f"unknown option {token!r}")
        if options["dtm"] is None:
            options["dtm"] = token
        else:
            raise ValueError(f"unexpected positional argument {token!r}")
        i += 1
    options["window_cells"] = int(options["window_cells"])
    options["tile_size_m"] = float(options["tile_size_m"])
    if options["window_cells"] <= 0:
        raise ValueError("--window-cells must be greater than zero")
    if options["tile_size_m"] <= 0:
        raise ValueError("--tile-size-m must be greater than zero")
    return options


def _raster(path):
    import numpy as np
    import rasterio

    with rasterio.open(path) as ds:
        arr = ds.read(1).astype(float)
        transform = ds.transform
        nodata = ds.nodata
        height, width = ds.height, ds.width
    if nodata is None:
        valid = np.isfinite(arr)
    elif isinstance(nodata, float) and math.isnan(nodata):
        valid = np.isfinite(arr)
    else:
        valid = (arr != nodata) & np.isfinite(arr)
    arr = np.where(valid, arr, float("nan"))
    return arr, transform, valid, (height, width)


def _jump_stats(a, b):
    import numpy as np

    diff = np.abs(np.asarray(a, dtype=float) - np.asarray(b, dtype=float))
    finite = diff[np.isfinite(diff)]
    if finite.size == 0:
        return 0.0, 0.0
    return float(np.mean(finite)), float(np.max(finite))


def _boundary_jumps(arr, axis, step):
    import numpy as np

    result = []
    n = arr.shape[axis]
    if step <= 0 or n < 2:
        return result
    i = step
    while i < n:
        if axis == 0:
            mean_jump, max_jump = _jump_stats(arr[i, :], arr[i - 1, :])
        else:
            mean_jump, max_jump = _jump_stats(arr[:, i], arr[:, i - 1])
        result.append({
            "index": int(i),
            "mean_abs_jump": round(mean_jump, 6),
            "max_abs_jump": round(max_jump, 6),
        })
        i += step
    return result


def run(root, config, argv):
    root = Path(root).expanduser()
    if not isinstance(config, dict):
        config = {}
    try:
        parsed = _parse_args(list(argv))
    except ValueError as exc:
        print(f"pnoa_preprocessor seams: {exc}", file=sys.stderr)
        return 2
    if parsed is None:
        print(_usage())
        return 0
    dtm_path = Path(parsed["dtm"]).expanduser() if parsed["dtm"] is not None else root / "processed" / "terrain" / "dtm.tif"
    out_path = Path(parsed["out"]).expanduser() if parsed["out"] is not None else root / "processed" / "metadata" / "seam_report.json"
    if not dtm_path.is_file():
        print(f"pnoa_preprocessor seams: DTM not found: {dtm_path}", file=sys.stderr)
        return 2
    try:
        import numpy as np

        arr, transform, valid, shape = _raster(dtm_path)
        height, width = shape
        px = abs(float(transform.a)) if transform.a else 1.0
        tile_size_cells = max(1, int(round(float(parsed["tile_size_m"]) / px)))
        window_cells = int(parsed["window_cells"])

        row_jumps = _boundary_jumps(arr, 0, window_cells)
        col_jumps = _boundary_jumps(arr, 1, window_cells)
        tile_row_jumps = _boundary_jumps(arr, 0, tile_size_cells)
        tile_col_jumps = _boundary_jumps(arr, 1, tile_size_cells)

        def _max_jump(jumps):
            if not jumps:
                return 0.0
            return max(float(j["max_abs_jump"]) for j in jumps)

        def _mean_jump(jumps):
            if not jumps:
                return 0.0
            return float(sum(float(j["mean_abs_jump"]) for j in jumps) / len(jumps))

        max_row = _max_jump(row_jumps)
        mean_row = _mean_jump(row_jumps)
        max_col = _max_jump(col_jumps)
        mean_col = _mean_jump(col_jumps)
        max_tile_row = _max_jump(tile_row_jumps)
        max_tile_col = _max_jump(tile_col_jumps)

        overall_max = max(max_row, max_col, max_tile_row, max_tile_col)
        verdict = "no seam" if overall_max < 0.5 else "seam detected"

        report = {
            "format": _FORMAT,
            "root": str(root),
            "command": "seams",
            "dtm": str(dtm_path),
            "window_cells": int(window_cells),
            "tile_size_m": float(parsed["tile_size_m"]),
            "tile_size_cells": int(tile_size_cells),
            "row_boundary_jumps": row_jumps,
            "col_boundary_jumps": col_jumps,
            "tile_row_jumps": tile_row_jumps,
            "tile_col_jumps": tile_col_jumps,
            "summary": {
                "max_row_jump": round(max_row, 6),
                "mean_row_jump": round(mean_row, 6),
                "max_col_jump": round(max_col, 6),
                "mean_col_jump": round(mean_col, 6),
                "max_tile_row_jump": round(max_tile_row, 6),
                "max_tile_col_jump": round(max_tile_col, 6),
            },
            "verdict": verdict,
        }
        payload = json.dumps(report, indent=2, sort_keys=True, allow_nan=False)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(payload + "\n", encoding="utf-8")
        print(payload)
        return 0
    except Exception as exc:
        print(f"pnoa_preprocessor seams: {exc}", file=sys.stderr)
        return 1


seams = run
main = run
__all__ = ["run", "seams", "main"]

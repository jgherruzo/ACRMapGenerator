"""Minimal DTM comparison report (SPEC 14, 15; T-15; T-23)."""

from __future__ import annotations

import json
import math
import random
import sys
from pathlib import Path
from typing import Any

_UNCONFIRMED = "UNCONFIRMED"
_FORMAT = "pnoa_compare_v1"


def _usage() -> str:
    return (
        "usage: python -m pnoa_preprocessor.cli compare "
        "[--dtm PATH] [--reference PATH] [--route GEOJSON] [--out PATH] "
        "[--samples N] [--seed N] [--edge-width-m M] [--corridor-buffer-m M] "
        "[--route-crs EPSG]\n"
    )


def _parse_args(argv):
    options = {
        "dtm": None, "reference": None, "route": None, "out": None,
        "samples": 10000, "seed": 0, "edge_width_m": 30.0, "corridor_buffer_m": 60.0,
        "route_crs": "EPSG:4326",
    }
    value_options = {
        "--dtm", "--reference", "--copernicus", "--route", "--out",
        "--samples", "--seed", "--edge-width-m", "--corridor-buffer-m",
        "--route-crs",
    }
    i = 0
    while i < len(argv):
        token = argv[i]
        if token in ("-h", "--help"):
            return None
        if token in value_options:
            if i + 1 >= len(argv):
                raise ValueError(f"{token} requires a value")
            key = token[2:].replace("-", "_")
            if token == "--copernicus":
                key = "reference"
            options[key] = argv[i + 1]
            i += 2
            continue
        if token.startswith("--") and "=" in token:
            name, value = token.split("=", 1)
            if name not in value_options:
                raise ValueError(f"unknown option {name!r}")
            key = name[2:].replace("-", "_")
            if name == "--copernicus":
                key = "reference"
            options[key] = value
            i += 1
            continue
        if token.startswith("-"):
            raise ValueError(f"unknown option {token!r}")
        if options["dtm"] is None:
            options["dtm"] = token
        elif options["reference"] is None:
            options["reference"] = token
        else:
            raise ValueError(f"unexpected positional argument {token!r}")
        i += 1
    options["samples"] = int(options["samples"])
    options["seed"] = int(options["seed"])
    options["edge_width_m"] = float(options["edge_width_m"])
    options["corridor_buffer_m"] = float(options["corridor_buffer_m"])
    if options["samples"] <= 0:
        raise ValueError("--samples must be greater than zero")
    return options


def _basic_stats(arr):
    import numpy as np
    flat = np.asarray(arr).ravel()
    finite = flat[np.isfinite(flat)]
    if finite.size == 0:
        return {"count": 0, "min": None, "max": None, "mean": None, "std": None, "median": None}
    return {
        "count": int(finite.size),
        "min": round(float(finite.min()), 6),
        "max": round(float(finite.max()), 6),
        "mean": round(float(finite.mean()), 6),
        "std": round(float(finite.std()), 6),
        "median": round(float(__import__("numpy").median(finite)), 6),
    }


def _raster_stats(path):
    import numpy as np
    import rasterio
    with rasterio.open(path) as ds:
        arr = ds.read(1)
        nodata = ds.nodata
        if nodata is None:
            valid = np.isfinite(arr.astype(float))
        elif (isinstance(nodata, float) and math.isnan(nodata)):
            valid = np.isfinite(arr.astype(float))
        else:
            valid = (arr != nodata) & np.isfinite(arr.astype(float))
        valid_arr = arr[valid].astype(float) if valid.any() else __import__("numpy").array([], dtype=float)
        return {
            "path": str(path),
            "crs": str(ds.crs) if ds.crs is not None else None,
            "crs_epsg": ds.crs.to_epsg() if ds.crs is not None else None,
            "width": int(ds.width),
            "height": int(ds.height),
            "transform": [float(ds.transform.a), float(ds.transform.b), float(ds.transform.c),
                          float(ds.transform.d), float(ds.transform.e), float(ds.transform.f)],
            "pixel_size_x": float(ds.res[0]),
            "pixel_size_y": float(ds.res[1]),
            "nodata": None if nodata is None else float(nodata),
            "valid_pixels": int(valid.sum()),
            "total_pixels": int(arr.size),
            "valid_pixel_percent": round(100.0 * float(valid.sum()) / float(arr.size), 6) if arr.size else 0.0,
            "stats": _basic_stats(valid_arr),
        }


def _align_reference(dtm_path, ref_path):
    import numpy as np
    import rasterio
    from rasterio.warp import reproject, Resampling
    with rasterio.open(dtm_path) as d:
        dtm_arr = d.read(1)
        dtm_transform = d.transform
        dtm_crs = d.crs
        dtm_nodata = d.nodata
        height, width = d.height, d.width
    with rasterio.open(ref_path) as r:
        ref_arr = np.full((height, width), (r.nodata if r.nodata is not None else float("nan")), dtype=float)
        reproject(
            source=rasterio.band(r, 1),
            destination=ref_arr,
            src_transform=r.transform,
            src_crs=r.crs,
            dst_transform=dtm_transform,
            dst_crs=dtm_crs,
            resampling=Resampling.bilinear,
            dst_nodata=(r.nodata if r.nodata is not None else float("nan")),
        )
        ref_nodata = r.nodata
    if dtm_nodata is None:
        dtm_valid = np.isfinite(dtm_arr.astype(float))
    elif (isinstance(dtm_nodata, float) and math.isnan(dtm_nodata)):
        dtm_valid = np.isfinite(dtm_arr.astype(float))
    else:
        dtm_valid = (dtm_arr != dtm_nodata) & np.isfinite(dtm_arr.astype(float))
    if ref_nodata is None:
        ref_valid = np.isfinite(ref_arr.astype(float))
    elif (isinstance(ref_nodata, float) and math.isnan(ref_nodata)):
        ref_valid = np.isfinite(ref_arr.astype(float))
    else:
        ref_valid = (ref_arr != ref_nodata) & np.isfinite(ref_arr.astype(float))
    valid = dtm_valid & ref_valid
    return dtm_arr.astype(float), ref_arr.astype(float), {"transform": dtm_transform, "width": width, "height": height}, valid, dtm_nodata, ref_nodata


def sample_point_diffs(dtm_path, ref_path, n=1000, seed=0):
    import numpy as np
    dtm_arr, ref_arr, profile, valid, dtm_nodata, ref_nodata = _align_reference(Path(dtm_path), Path(ref_path))
    indices = np.argwhere(valid)
    if indices.size == 0:
        return []
    rng = random.Random(int(seed))
    chosen = rng.sample(list(range(len(indices))), min(int(n), len(indices)))
    transform = profile["transform"]
    result = []
    for idx in chosen:
        r, c = indices[idx]
        x = transform.c + (c + 0.5) * transform.a
        y = transform.f + (r + 0.5) * transform.e
        dval = float(dtm_arr[r, c])
        rval = float(ref_arr[r, c])
        result.append({
            "row": int(r), "col": int(c),
            "x": round(float(x), 6), "y": round(float(y), 6),
            "dtm_m": round(dval, 6), "reference_m": round(rval, 6),
            "diff_m": round(dval - rval, 6),
        })
    return result


def copernicus_offset_at_corridor_edge(dtm_path, ref_path, route_path=None, corridor_buffer_m=60.0, edge_width_m=30.0, seed=0, route_crs="EPSG:4326"):
    import numpy as np
    dtm_arr, ref_arr, profile, valid, dtm_nodata, ref_nodata = _align_reference(Path(dtm_path), Path(ref_path))
    diff = dtm_arr - ref_arr
    transform = profile["transform"]
    height, width = dtm_arr.shape
    if route_path is not None and Path(route_path).is_file():
        try:
            import json as _json
            route = _json.loads(Path(route_path).read_text(encoding="utf-8"))
            coords = []
            def collect(obj):
                if isinstance(obj, dict):
                    if "coordinates" in obj:
                        collect(obj["coordinates"])
                    else:
                        for v in obj.values():
                            collect(v)
                elif isinstance(obj, (list, tuple)):
                    if len(obj) >= 2 and all(isinstance(v, (int, float)) for v in obj[:2]):
                        coords.append((float(obj[0]), float(obj[1])))
                    else:
                        for v in obj:
                            collect(v)
            collect(route)
            try:
                import rasterio
                with rasterio.open(dtm_path) as d:
                    if d.crs is not None and d.crs.to_epsg() not in (None, 4326):
                        import pyproj
                        transformer = pyproj.Transformer.from_crs(route_crs, f"EPSG:{d.crs.to_epsg()}", always_xy=True)
                        coords = [transformer.transform(x, y) for x, y in coords]
            except Exception:
                pass
            if coords:
                cx = np.array([c[0] for c in coords])
                cy = np.array([c[1] for c in coords])
                if cx.size > 2000:
                    step = max(1, cx.size // 2000)
                    cx = cx[::step]
                    cy = cy[::step]
                xs = transform.c + (np.arange(width) + 0.5) * transform.a
                ys = transform.f + (np.arange(height) + 0.5) * transform.e
                band = np.zeros((height, width), dtype=bool)
                for r in range(height):
                    y = ys[r]
                    dx = xs[None, :] - cx[:, None]
                    dy = y - cy[:, None]
                    d2 = dx * dx + dy * dy
                    mind = np.sqrt(d2.min(axis=0))
                    band[r, :] = (mind >= corridor_buffer_m - edge_width_m) & (mind <= corridor_buffer_m + edge_width_m)
                mask = valid & band
            else:
                mask = np.zeros_like(valid)
        except Exception:
            mask = np.zeros_like(valid)
    else:
        edge = edge_width_m
        xs = transform.c + (np.arange(width) + 0.5) * transform.a
        ys = transform.f + (np.arange(height) + 0.5) * transform.e
        minx, maxx = float(xs.min()), float(xs.max())
        miny, maxy = float(ys.min()), float(ys.max())
        band = (
            (xs[None, :] <= minx + edge)
            | (xs[None, :] >= maxx - edge)
            | (ys[:, None] <= miny + edge)
            | (ys[:, None] >= maxy - edge)
        )
        mask = valid & band
    vals = diff[mask]
    finite_vals = vals[np.isfinite(vals)] if vals.size else __import__("numpy").array([], dtype=float)
    return {
        "method": "corridor-edge band" if route_path else "outer-bounds band",
        "corridor_buffer_m": float(corridor_buffer_m),
        "edge_width_m": float(edge_width_m),
        "sample_count": int(finite_vals.size),
        "mean_offset_m": round(float(finite_vals.mean()), 6) if finite_vals.size else None,
        "std_offset_m": round(float(finite_vals.std()), 6) if finite_vals.size else None,
        "median_offset_m": round(float(__import__("numpy").median(finite_vals)), 6) if finite_vals.size else None,
        "min_offset_m": round(float(finite_vals.min()), 6) if finite_vals.size else None,
        "max_offset_m": round(float(finite_vals.max()), 6) if finite_vals.size else None,
    }


def run(root, config, argv):
    root = Path(root).expanduser()
    if not isinstance(config, dict):
        config = {}
    try:
        parsed = _parse_args(list(argv))
    except ValueError as exc:
        print(f"pnoa_preprocessor compare: {exc}", file=sys.stderr)
        return 2
    if parsed is None:
        print(_usage())
        return 0
    dtm_path = Path(parsed["dtm"]).expanduser() if parsed["dtm"] is not None else root / "processed" / "terrain" / "dtm.tif"
    ref_path = Path(parsed["reference"]).expanduser() if parsed["reference"] is not None else None
    route_path = Path(parsed["route"]).expanduser() if parsed["route"] is not None else None
    out_path = Path(parsed["out"]).expanduser() if parsed["out"] is not None else root / "processed" / "metadata" / "comparison_report.json"
    if not dtm_path.is_file():
        print(f"pnoa_preprocessor compare: DTM not found: {dtm_path}", file=sys.stderr)
        return 2
    if ref_path is None or not ref_path.is_file():
        print(f"pnoa_preprocessor compare: reference raster not found: {ref_path}", file=sys.stderr)
        return 2
    try:
        import numpy as np
        dtm_stats = _raster_stats(dtm_path)
        ref_stats = _raster_stats(ref_path)
        dtm_arr, ref_arr, profile, valid, dtm_nodata, ref_nodata = _align_reference(dtm_path, ref_path)
        diff = (dtm_arr - ref_arr)[valid] if valid.any() else []
        diff_arr = np.asarray(diff, dtype=float)
        diff_stats = _basic_stats(diff_arr)
        rmse = round(float(np.sqrt(np.mean(diff_arr ** 2))), 6) if diff_arr.size else None
        diff_stats["rmse"] = rmse
        diff_stats["mae"] = round(float(np.mean(np.abs(diff_arr))), 6) if diff_arr.size else None
        diff_stats["bias"] = round(float(np.mean(diff_arr)), 6) if diff_arr.size else None
        samples = sample_point_diffs(dtm_path, ref_path, n=parsed["samples"], seed=parsed["seed"])
        edge = copernicus_offset_at_corridor_edge(
            dtm_path, ref_path, route_path=route_path,
            corridor_buffer_m=parsed["corridor_buffer_m"],
            edge_width_m=parsed["edge_width_m"], seed=parsed["seed"],
            route_crs=parsed["route_crs"],
        )
        report = {
            "format": _FORMAT,
            "root": str(root),
            "command": "compare",
            "dtm": dtm_stats,
            "reference": ref_stats,
            "valid_pixels": int(valid.sum()),
            "valid_pixel_percent": round(100.0 * float(valid.sum()) / float(valid.size), 6) if valid.size else 0.0,
            "difference": diff_stats,
            "sample_count": len(samples),
            "sample_point_diffs": samples[:100],
            "copernicus_offset_at_corridor_edge": edge,
            "known_limitations": [
                "Reference grid resampled to the DTM grid with bilinear interpolation.",
                "Corridor-edge offset is an approximation based on distance to route vertices.",
            ],
        }
        payload = json.dumps(report, indent=2, sort_keys=True, allow_nan=False)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(payload + "\n", encoding="utf-8")
        print(payload)
        return 0
    except Exception as exc:
        print(f"pnoa_preprocessor compare: {exc}", file=sys.stderr)
        return 1


compare = run
compare_datasets = run
compare_dtm = run
main = run

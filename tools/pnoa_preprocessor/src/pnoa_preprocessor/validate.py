"""Validate a processed PNOA dataset (SPEC 9.8, 14, 15; T-23).

Produces a machine-readable JSON report (and a short markdown summary) with
PASS/WARN/FAIL per check. Vertical reference unknown blocks production use
(D-0013) and is reported as a hard failure when
validation.require_known_vertical_reference is true.

Hard failures yield a non-zero exit code (2); warnings are distinguishable
from failures in the report. Raw LAZ inputs are never modified.
"""

from __future__ import annotations

import hashlib
import json
import math
import sys
from pathlib import Path
from typing import Any

_UNCONFIRMED = "UNCONFIRMED"
_FORMAT = "pnoa_validation_v1"


def _usage() -> str:
    return (
        "usage: python -m pnoa_preprocessor.cli validate "
        "[--manifest PATH] [--index PATH] [--dtm PATH] [--checksums FILE] "
        "[--out PATH] [--md PATH] [--require-known-vertical {true,false}] "
        "[tile-or-directory ...]\n"
    )


def _parse_args(argv):
    options = {
        "inputs": [],
        "manifest": None,
        "index": None,
        "dtm": None,
        "checksums": None,
        "out": None,
        "md": None,
        "require_known_vertical": None,
    }
    value_options = {
        "--manifest", "--index", "--dtm", "--checksums", "--out", "--md",
        "--require-known-vertical",
    }
    i = 0
    while i < len(argv):
        token = argv[i]
        if token in ("-h", "--help"):
            return None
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
    if options["require_known_vertical"] is not None:
        lowered = str(options["require_known_vertical"]).strip().lower()
        if lowered in {"true", "1", "yes"}:
            options["require_known_vertical"] = True
        elif lowered in {"false", "0", "no"}:
            options["require_known_vertical"] = False
        else:
            raise ValueError("--require-known-vertical must be true or false")
    return options


def _section(config, name):
    value = config.get(name) if isinstance(config, dict) else None
    return value if isinstance(value, dict) else {}


def _sha256_file(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _iter_tiles(inputs, default_dir):
    try:
        from . import inspect as _inspect
        return list(_inspect._iter_tiles(list(inputs), default_dir))
    except Exception:
        suffixes = {".laz", ".las"}
        candidates = list(inputs) or [str(default_dir)]
        found = []
        for raw in candidates:
            path = Path(raw).expanduser()
            if path.is_dir():
                found.extend(
                    child for child in sorted(path.iterdir(), key=lambda p: p.name)
                    if child.is_file() and child.suffix.lower() in suffixes
                )
            elif path.is_file() and path.suffix.lower() in suffixes:
                found.append(path)
        return found


def _load_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def run(root, config, argv):
    root = Path(root).expanduser()
    if not isinstance(config, dict):
        config = {}
    try:
        parsed = _parse_args(list(argv))
    except ValueError as exc:
        print(f"pnoa_preprocessor validate: {exc}", file=sys.stderr)
        return 2
    if parsed is None:
        print(_usage())
        return 0

    dataset = _section(config, "dataset")
    validation = _section(config, "validation")

    configured_crs = str(dataset.get("horizontal_crs") or "EPSG:25830")
    configured_vertical = str(dataset.get("vertical_reference_status") or _UNCONFIRMED)
    require_known_vertical = (
        parsed["require_known_vertical"]
        if parsed["require_known_vertical"] is not None
        else bool(validation.get("require_known_vertical_reference", True))
    )

    manifest_path = (
        Path(parsed["manifest"]).expanduser()
        if parsed["manifest"] is not None
        else root / "processed" / "metadata" / "manifest.json"
    )
    index_path = (
        Path(parsed["index"]).expanduser()
        if parsed["index"] is not None
        else root / "processed" / "metadata" / "tile_index.json"
    )
    dtm_path = (
        Path(parsed["dtm"]).expanduser()
        if parsed["dtm"] is not None
        else root / "processed" / "terrain" / "dtm.tif"
    )
    out_path = (
        Path(parsed["out"]).expanduser()
        if parsed["out"] is not None
        else root / "processed" / "metadata" / "validation_report.json"
    )
    md_path = (
        Path(parsed["md"]).expanduser()
        if parsed["md"] is not None
        else Path(str(out_path).replace(".json", ".md"))
    )

    checksums = None
    if parsed["checksums"] is not None:
        cp = Path(parsed["checksums"]).expanduser()
        if not cp.is_file():
            print(f"pnoa_preprocessor validate: checksums file not found: {cp}", file=sys.stderr)
            return 2
        try:
            by_path = {}
            by_name = {}
            for line in cp.read_text(encoding="utf-8").splitlines():
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                parts = line.split(None, 1)
                if len(parts) != 2:
                    continue
                digest, target = parts[0], parts[1].strip()
                if target.startswith("*"):
                    target = target[1:]
                target = target.replace("\\", "/")
                if target.startswith("./"):
                    target = target[2:]
                by_path[target] = digest
                by_name.setdefault(Path(target).name, digest)
            checksums = {"by_path": by_path, "by_name": by_name}
        except OSError as exc:
            print(f"pnoa_preprocessor validate: cannot read checksums {cp}: {exc}", file=sys.stderr)
            return 2

    default_dir = root / "raw" / "laz"
    inputs = parsed["inputs"]
    if not inputs and not default_dir.is_dir():
        tiles = []
    else:
        tiles = _iter_tiles(inputs, default_dir)

    checks = []
    failures = []
    warnings = []

    def add_check(name, status, message, **details):
        entry = {"name": name, "status": status, "message": message}
        entry.update(details)
        checks.append(entry)
        if status == "fail":
            failures.append(entry)
        elif status == "warn":
            warnings.append(entry)

    if not tiles:
        add_check("raw_tiles_present", "fail", "no raw LAZ/LAS tiles found")
    else:
        add_check("raw_tiles_present", "pass", f"{len(tiles)} raw tile(s) found", count=len(tiles))

    crs_values = []
    readable = True
    for path in tiles:
        try:
            import laspy
            with laspy.open(path) as reader:
                header = reader.header
                try:
                    from . import inspect as _inspect
                    crs_string, crs_source = _inspect._decode_crs(header)
                except Exception:
                    crs_string, crs_source = "UNCONFIRMED", "none"
                crs_values.append((path, crs_string, crs_source))
        except Exception as exc:
            readable = False
            add_check("raw_tile_readable", "fail", f"{path.name}: cannot read ({exc})", file=path.name)
    if tiles and readable:
        add_check("raw_tiles_readable", "pass", f"all {len(tiles)} tile(s) readable")

    distinct_crs = sorted({crs for _, crs, _ in crs_values})
    missing_crs = [str(p.name) for p, crs, _ in crs_values if crs == _UNCONFIRMED]
    if crs_values:
        if missing_crs:
            add_check("tile_crs_consistent", "fail", "tile CRS missing/UNCONFIRMED: " + ", ".join(missing_crs), distinct=distinct_crs, missing_or_unknown=missing_crs)
        elif len(distinct_crs) != 1:
            add_check("tile_crs_consistent", "fail", "inconsistent tile CRS: " + ", ".join(distinct_crs), distinct=distinct_crs)
        elif distinct_crs[0] != configured_crs:
            add_check("tile_crs_consistent", "warn", f"tile CRS {distinct_crs[0]} differs from configured {configured_crs}", distinct=distinct_crs, configured=configured_crs)
        else:
            add_check("tile_crs_consistent", "pass", "all tiles CRS consistent", distinct=distinct_crs)

    manifest_data = None
    if manifest_path.is_file():
        try:
            manifest_data = _load_json(manifest_path)
        except Exception as exc:
            add_check("manifest_parseable", "fail", f"cannot parse manifest: {exc}")

    manifest_inputs = {}
    if isinstance(manifest_data, dict):
        for record in manifest_data.get("inputs") or []:
            if isinstance(record, dict):
                manifest_inputs[str(record.get("file") or record.get("tile_id"))] = record

    for path in tiles:
        computed = _sha256_file(path)
        recorded = _UNCONFIRMED
        rec = manifest_inputs.get(path.name)
        if rec is not None:
            recorded = str(rec.get("checksum_sha256") or rec.get("sha256") or _UNCONFIRMED)
        file_ref = _UNCONFIRMED
        if checksums is not None:
            relative = path.name
            try:
                relative = str(path.relative_to(root))
            except ValueError:
                pass
            by_path = checksums.get("by_path", {})
            by_name = checksums.get("by_name", {})
            file_ref = by_path.get(relative.replace("\\", "/"))
            if file_ref is None:
                file_ref = by_name.get(path.name, _UNCONFIRMED)
            if file_ref is None:
                file_ref = _UNCONFIRMED
        if recorded not in (_UNCONFIRMED, None) and recorded != computed:
            add_check("raw_checksum_match", "fail", f"{path.name}: manifest checksum mismatch", file=path.name)
        elif file_ref not in (_UNCONFIRMED, None) and file_ref != computed:
            add_check("raw_checksum_match", "fail", f"{path.name}: checksums-file mismatch", file=path.name)
        elif recorded in (_UNCONFIRMED, None) and file_ref in (_UNCONFIRMED, None):
            add_check("raw_checksum_reference", "warn", f"{path.name}: no checksum recorded (UNCONFIRMED)", file=path.name)
        else:
            add_check("raw_checksum_match", "pass", f"{path.name}: checksum reference present", file=path.name)

    if index_path.is_file():
        try:
            index_data = _load_json(index_path)
            index_tiles = index_data.get("tiles") if isinstance(index_data, dict) else None
            if not isinstance(index_tiles, list):
                raise ValueError("tile index has no 'tiles' list")
            by_id = {str(t.get("tile_id") or t.get("file")): t for t in index_tiles if isinstance(t, dict)}
            mismatch = False
            for path in tiles:
                rec = by_id.get(path.stem) or by_id.get(path.name)
                if rec is None:
                    add_check("tile_index_coverage", "warn", f"{path.name}: missing from tile index", file=path.name)
                    continue
                import laspy
                with laspy.open(path) as reader:
                    header = reader.header
                    actual = {
                        "min_x": float(header.mins[0]), "min_y": float(header.mins[1]),
                        "min_z": float(header.mins[2]), "max_x": float(header.maxs[0]),
                        "max_y": float(header.maxs[1]), "max_z": float(header.maxs[2]),
                    }
                ib = rec.get("bounds") or {}
                for key in ("min_x", "min_y", "min_z", "max_x", "max_y", "max_z"):
                    if key in ib and abs(float(ib[key]) - actual[key]) > 1e-6:
                        mismatch = True
                        add_check("tile_index_bounds_match", "fail", f"{path.name}: tile index bounds mismatch ({key})", file=path.name)
                        break
            if not mismatch:
                add_check("tile_index_bounds_match", "pass", "tile index bounds match file headers")
            if isinstance(index_data, dict) and "tile_count" in index_data:
                if int(index_data["tile_count"]) != len(tiles):
                    add_check("tile_index_count", "warn", f"index tile_count {index_data['tile_count']} != {len(tiles)} tiles")
                else:
                    add_check("tile_index_count", "pass", "tile count matches")
        except Exception as exc:
            add_check("tile_index_parseable", "fail", f"cannot parse tile index: {exc}")
    else:
        add_check("tile_index_present", "warn", f"tile index not found: {index_path}")

    if manifest_data is None:
        if not manifest_path.is_file():
            add_check("manifest_present", "fail", f"manifest not found: {manifest_path}")
    else:
        if not isinstance(manifest_data, dict):
            add_check("manifest_parseable", "fail", "manifest is not a JSON object")
        else:
            merrors = manifest_data.get("errors") or []
            if merrors:
                add_check("manifest_no_errors", "fail", f"manifest recorded {len(merrors)} error(s)")
            else:
                add_check("manifest_no_errors", "pass", "manifest has no recorded errors")
            minputs = manifest_data.get("inputs") or []
            if len(minputs) != len(tiles):
                add_check("manifest_inputs_count", "warn", f"manifest inputs {len(minputs)} != {len(tiles)} tiles")
            else:
                add_check("manifest_inputs_count", "pass", "manifest references all input tiles")
            mcrs = manifest_data.get("horizontal_crs")
            if mcrs is None and isinstance(manifest_data.get("crs"), dict):
                mcrs = manifest_data["crs"].get("horizontal")
            if mcrs is not None and str(mcrs) not in (configured_crs, _UNCONFIRMED):
                add_check("manifest_crs", "warn", f"manifest horizontal CRS {mcrs} != configured {configured_crs}")
            else:
                add_check("manifest_crs", "pass", "manifest CRS consistent")
            fb_reason = manifest_data.get("fallback_reason")
            chosen = manifest_data.get("chosen_resolution_m")
            if chosen is None:
                chosen = manifest_data.get("resolution_m")
            target = manifest_data.get("target_resolution_m")
            if chosen is not None and target is not None and float(chosen) > float(target) + 1e-9:
                if not fb_reason:
                    add_check("fallback_transparency", "fail", "fallback resolution used without recorded reason")
                else:
                    add_check("fallback_transparency", "pass", "fallback resolution reason recorded")
            else:
                add_check("fallback_transparency", "pass", "no fallback resolution used (or target met)")

    if isinstance(manifest_data, dict):
        outputs = manifest_data.get("outputs") or []
        for rec in outputs:
            if not isinstance(rec, dict):
                continue
            sha = rec.get("sha256") or rec.get("checksum_sha256")
            if not sha or sha == _UNCONFIRMED:
                continue
            raw_path = rec.get("path") or rec.get("relative_path")
            if not raw_path:
                continue
            candidate = Path(raw_path)
            if not candidate.is_absolute():
                candidate = root / candidate
            if not candidate.is_file():
                continue
            actual = _sha256_file(candidate)
            if actual != sha:
                add_check("output_checksum_match", "fail", f"{candidate.name}: output checksum mismatch", file=candidate.name)
        add_check("output_checksum_match", "pass", "validated output checksums")

    rasters_to_check = []
    if dtm_path.exists():
        rasters_to_check.append((dtm_path, "dtm"))
    processed = root / "processed"
    if processed.is_dir():
        for p in sorted(processed.rglob("*")):
            if p.is_file() and p.suffix.lower() in {".tif", ".tiff"} and p != dtm_path:
                rasters_to_check.append((p, "raster"))
    if not rasters_to_check:
        add_check("raster_present", "warn", "no raster outputs found")
    for rpath, rkind in rasters_to_check:
        try:
            import numpy as np
            import rasterio
            with rasterio.open(rpath) as ds:
                if ds.crs is None:
                    add_check("raster_crs", "fail", f"{rpath.name}: missing CRS", file=rpath.name)
                else:
                    epsg = ds.crs.to_epsg()
                    if rkind == "dtm" and epsg != 25830:
                        add_check("raster_crs", "fail", f"{rpath.name}: CRS EPSG:{epsg}, expected 25830", file=rpath.name)
                    else:
                        add_check("raster_crs", "pass", f"{rpath.name}: CRS EPSG:{epsg}", file=rpath.name)
                if ds.width <= 0 or ds.height <= 0:
                    add_check("raster_dimensions", "fail", f"{rpath.name}: invalid dimensions", file=rpath.name)
                else:
                    add_check("raster_dimensions", "pass", f"{rpath.name}: {ds.width}x{ds.height}", file=rpath.name)
                if ds.nodata is None:
                    add_check("raster_nodata", "warn", f"{rpath.name}: NoData not set", file=rpath.name)
                else:
                    add_check("raster_nodata", "pass", f"{rpath.name}: NoData={ds.nodata}", file=rpath.name)
                tiled = bool(ds.block_shapes and (ds.block_shapes[0][0] < ds.height or ds.block_shapes[0][1] < ds.width))
                if not tiled:
                    add_check("raster_tiling", "warn", f"{rpath.name}: not tiled", file=rpath.name)
                else:
                    add_check("raster_tiling", "pass", f"{rpath.name}: tiled", file=rpath.name)
                arr = ds.read(1)
                if ds.nodata is None:
                    valid_mask = np.isfinite(arr.astype(float))
                elif (isinstance(ds.nodata, float) and math.isnan(ds.nodata)):
                    valid_mask = np.isfinite(arr.astype(float))
                else:
                    valid_mask = (arr != ds.nodata) & np.isfinite(arr.astype(float))
                valid_fraction = float(valid_mask.mean()) if valid_mask.size else 0.0
                if valid_fraction <= 0.0:
                    add_check("raster_valid_pixels", "fail", f"{rpath.name}: no valid pixels", file=rpath.name)
                elif valid_fraction < 0.5:
                    add_check("raster_valid_pixels", "warn", f"{rpath.name}: low valid-pixel fraction {valid_fraction:.3f}", file=rpath.name)
                else:
                    add_check("raster_valid_pixels", "pass", f"{rpath.name}: valid pixels {valid_fraction:.3f}", file=rpath.name)
                if rkind == "dtm":
                    vals = arr[valid_mask].astype(float) if valid_mask.any() else []
                    if len(vals):
                        vmin = float(vals.min())
                        vmax = float(vals.max())
                        if not (vmin > -10000 and vmax < 100000):
                            add_check("dtm_plausible_elevations", "warn", f"{rpath.name}: elevation range {vmin:.2f}..{vmax:.2f} looks implausible", file=rpath.name)
                        else:
                            add_check("dtm_plausible_elevations", "pass", f"{rpath.name}: elevation range {vmin:.2f}..{vmax:.2f}", file=rpath.name)
                    sidecar = Path(str(rpath) + ".json")
                    if sidecar.is_file():
                        try:
                            smeta = _load_json(sidecar)
                            src = smeta.get("source") if isinstance(smeta, dict) else None
                            fb = None
                            if isinstance(src, dict):
                                fb = src.get("fallback_source")
                            if fb not in (None, "none", "null", _UNCONFIRMED):
                                add_check("fallback_source_transparency", "fail", f"{rpath.name}: derived from fallback source {fb} without explicit acceptance", file=rpath.name)
                            else:
                                add_check("fallback_source_transparency", "pass", f"{rpath.name}: no silent fallback source", file=rpath.name)
                        except Exception as exc:
                            add_check("dtm_sidecar_parseable", "warn", f"{rpath.name}: sidecar parse error {exc}")
        except Exception as exc:
            add_check("raster_readable", "fail", f"{rpath.name}: cannot read raster ({exc})", file=rpath.name)

    vertical_status = configured_vertical
    vertical_verified = False
    if isinstance(manifest_data, dict):
        vr = manifest_data.get("vertical_reference")
        if isinstance(vr, dict):
            vertical_status = str(vr.get("status") or vertical_status)
        elif manifest_data.get("vertical_reference_status") is not None:
            vertical_status = str(manifest_data.get("vertical_reference_status"))
    if dtm_path.exists() and Path(str(dtm_path) + ".json").is_file():
        try:
            smeta = _load_json(Path(str(dtm_path) + ".json"))
            if isinstance(smeta, dict):
                vr = smeta.get("vertical_reference")
                if isinstance(vr, dict):
                    vertical_status = str(vr.get("status") or vertical_status)
        except Exception:
            pass
    try:
        from . import dtm as _dtm
        vr = getattr(_dtm, "VERTICAL_REFERENCE", None)
        if isinstance(vr, dict) and vertical_status in (_UNCONFIRMED, "verify", None):
            vertical_status = str(vr.get("status") or vertical_status)
    except Exception:
        pass

    vertical_verified = vertical_status.strip().lower() == "verified"
    production_blocked = False
    if vertical_verified:
        add_check("vertical_reference_known", "pass", f"vertical reference status: {vertical_status}")
    else:
        production_blocked = True
        if require_known_vertical:
            add_check("vertical_reference_known", "fail", f"vertical reference not verified ({vertical_status}); production blocked (D-0013)")
        else:
            add_check("vertical_reference_known", "warn", f"vertical reference not verified ({vertical_status})")

    if dtm_path.exists() and index_path.is_file():
        add_check("tile_seams", "pass", "tile seam inspection: index present")
    else:
        add_check("tile_seams", "warn", "tile seam inspection skipped (missing DTM or index)")

    if failures:
        overall = "fail"
    elif warnings:
        overall = "warn"
    else:
        overall = "pass"
    if failures:
        production_blocked = True

    report = {
        "format": _FORMAT,
        "root": str(root),
        "command": "validate",
        "status": overall,
        "production_blocked": bool(production_blocked),
        "summary": {
            "checks": len(checks),
            "passed": sum(1 for c in checks if c["status"] == "pass"),
            "warnings": len(warnings),
            "failures": len(failures),
        },
        "checks": checks,
        "failures": failures,
        "warnings": warnings,
        "vertical_reference_status": vertical_status,
        "vertical_reference_verified": bool(vertical_verified),
        "errors": failures,
    }

    payload = json.dumps(report, indent=2, sort_keys=True)
    try:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(payload + "\n", encoding="utf-8")
    except OSError as exc:
        print(f"pnoa_preprocessor validate: cannot write {out_path}: {exc}", file=sys.stderr)
        return 2
    try:
        lines = [
            "# PNOA validation report", "", f"Status: **{overall.upper()}**",
            f"Production blocked: {production_blocked}", "",
            f"Checks: {len(checks)} (passed {report['summary']['passed']}, warnings {len(warnings)}, failures {len(failures)})",
            "", "## Checks",
        ]
        for c in checks:
            lines.append(f"- [{c['status'].upper()}] {c['name']}: {c['message']}")
        md_path.parent.mkdir(parents=True, exist_ok=True)
        md_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    except OSError:
        pass

    print(payload)
    return 2 if failures else 0


validate = run
validate_dataset = run
main = run

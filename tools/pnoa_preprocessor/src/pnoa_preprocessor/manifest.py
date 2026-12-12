"""Machine-readable provenance manifest for processed PNOA data (SPEC 5/9, T-22).

The manifest records, in one deterministic JSON document: the raw LAZ inputs
(as SHA-256 *references* from an optional checksums file -- the inputs
themselves are never hashed, copied or modified), every derived output found
under ``<data_root>/processed/`` plus any explicitly named outputs (each with
its computed SHA-256 when it exists), the horizontal CRS aggregate read from
the tile headers, the vertical-reference status/block, the DTM resolution
decision (target vs. fallback, with its reason, from ``dtm.choose_resolution``)
and full provenance (software versions, config and its fingerprint).

Original LAZ files are immutable (D-0012): this module only reads tile
headers -- and, unless ``--header-only`` is given, classification codes in
chunks via the tile-index / resolution helpers -- never whole clouds.

CRS handling follows ``dtm._validate_horizontal_crs`` for the *derived*
horizontal CRS, but a missing/inconsistent/non-25830 tile CRS does not fail
the manifest: it is recorded in the ``crs`` aggregate instead of being
guessed (D-0014).  Output is deterministic: inputs sorted by filename,
outputs sorted by path, ``json.dumps(sort_keys=True, indent=2)``.
"""

from __future__ import annotations

import copy
import fnmatch
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable, Sequence

_UNCONFIRMED = "UNCONFIRMED"
_MANIFEST_FORMAT = "pnoa_manifest_v1"
_FORMAT = _MANIFEST_FORMAT

_CHUNK_SIZE = 1_000_000
_MAX_DISCOVERED_OUTPUTS = 10_000
_DECISIONS = ("D-0012", "D-0031", "D-0032", "D-0034")
_IMMUTABILITY_NOTE = (
    "Raw LAZ inputs are immutable read-only references: they are never "
    "modified, copied, rewritten or hashed by this command. Derived outputs "
    "under processed/ are recorded with SHA-256 checksums."
)
_VERTICAL_NOTE = "header does not encode vertical CRS; do not infer"

# Used only when ``dtm`` cannot be imported at all; never presented as verified.
_FALLBACK_VERTICAL_REFERENCE: dict[str, Any] = {
    "status": _UNCONFIRMED,
    "method": _UNCONFIRMED,
    "description": "dtm module unavailable; vertical reference not confirmed here.",
    "geoid_model": _UNCONFIRMED,
    "datum_kind": _UNCONFIRMED,
    "source_crs_horizontal": _UNCONFIRMED,
    "source_vertical_crs_in_file": None,
    "transformation": None,
    "z_unit": "m",
    "z_values_preserved": True,
    "caveats": ["dtm.VERTICAL_REFERENCE unavailable in this environment."],
    "source_decision": "D-0032",
    "source_spec": _UNCONFIRMED,
}


def _usage() -> str:
    return (
        "usage: python -m pnoa_preprocessor.cli manifest "
        "[--out PATH] [--checksums FILE] [--index PATH] [--dtm PATH] "
        "[--dtm-sidecar PATH] [--output PATH ...] [--header-only] "
        "[tile-or-directory ...]\n"
        "  defaults to <data_root>/raw/laz/*.laz and *.las, out "
        "<data_root>/processed/metadata/manifest.json"
    )


def _parse_args(argv: list[str]) -> dict[str, Any] | None:
    """Parse the manifest CLI arguments; return ``None`` when help was requested."""
    outputs: list[str] = []
    options: dict[str, Any] = {
        "inputs": [],
        "out": None,
        "checksums": None,
        "index": None,
        "dtm": None,
        "dtm_sidecar": None,
        "output": outputs,
        "outputs": outputs,
        "header_only": False,
    }
    value_options = {
        "--out",
        "--checksums",
        "--index",
        "--dtm",
        "--dtm-sidecar",
        "--output",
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

        key = token[2:].replace("-", "_")
        if key == "output":
            outputs.append(value)
        else:
            options[key] = value
    return options


# ---------------------------------------------------------------------------
# Small config / path helpers
# ---------------------------------------------------------------------------


def _section(config: dict[str, Any], name: str) -> dict[str, Any]:
    value = config.get(name) if isinstance(config, dict) else None
    return value if isinstance(value, dict) else {}


def _first_value(sources: Iterable[dict[str, Any]], keys: Iterable[str]) -> Any:
    for source in sources:
        if not isinstance(source, dict):
            continue
        for key in keys:
            value = source.get(key)
            if value is not None and value != "":
                return value
    return None


def _float_value(sources: Iterable[dict[str, Any]], keys: Iterable[str], default: float) -> float:
    value = _first_value(sources, keys)
    try:
        return float(value) if value is not None else float(default)
    except (TypeError, ValueError):
        return float(default)


def _ground_classes(config: dict[str, Any]) -> list[int]:
    raw = _first_value(
        [_section(config, "processing"), config],
        ("ground_class_codes", "ground_classes", "ground_class"),
    )
    if raw is None:
        return [2]
    if isinstance(raw, (int, float)):
        return [int(raw)]
    try:
        codes = [int(code) for code in raw]
    except (TypeError, ValueError):
        return [2]
    return codes or [2]


def _resolution_config(config: dict[str, Any]) -> tuple[float, float]:
    processing = _section(config, "processing")
    target = _float_value(
        [processing, config],
        ("target_dtm_resolution_m", "target_resolution_m", "dtm_target_resolution_m"),
        0.5,
    )
    fallback = _float_value(
        [processing, config],
        (
            "fallback_dtm_resolution_m",
            "fallback_resolution_m",
            "dtm_fallback_resolution_m",
        ),
        1.0,
    )
    return target, fallback


def _json_safe(value: Any) -> Any:
    """Return a JSON-serialisable copy (``Path`` etc. become strings)."""
    try:
        return json.loads(json.dumps(value, default=str, sort_keys=True))
    except Exception:
        return str(value)


def _config_fingerprint(config: dict[str, Any]) -> str:
    payload = json.dumps(_json_safe(config), sort_keys=True, default=str)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _display_path(path: Path, root: Path) -> str:
    """Path relative to ``root`` (POSIX) when possible, else the path as given."""
    candidate = Path(path).expanduser()
    for base in (root, Path(root).expanduser()):
        try:
            return candidate.relative_to(base).as_posix()
        except ValueError:
            continue
    try:
        return candidate.resolve().relative_to(Path(root).expanduser().resolve()).as_posix()
    except Exception:
        return str(candidate)


def _path_key(path: Path) -> str:
    candidate = Path(path).expanduser()
    try:
        return str(candidate.resolve())
    except Exception:
        return str(candidate)


def _sha256_file(path: Path) -> str:
    """SHA-256 a (derived output) file in chunks."""
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


# ---------------------------------------------------------------------------
# Checksums file (sha256sum-style; raw inputs are referenced, never hashed)
# ---------------------------------------------------------------------------


def _normalise_checksum_path(value: str) -> str:
    value = value.strip()
    if value.startswith("./"):
        value = value[2:]
    return value.replace("\\", "/")


def _load_checksums(path: Path) -> dict[str, dict[str, str]]:
    """Parse a ``sha256sum``-style file; match by relative path, then basename."""
    by_path: dict[str, str] = {}
    by_name: dict[str, str] = {}
    for line in Path(path).read_text(encoding="utf-8").splitlines():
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


def _merge_checksums(*checksums):
    items = []
    for c in checksums:
        if isinstance(c, (list, tuple)):
            items.extend(c)
        elif c is not None:
            items.append(c)
    by_path = {}
    by_name = {}
    for c in items:
        if not isinstance(c, dict):
            continue
        for k, v in (c.get("by_path") or {}).items():
            by_path[k] = v
        for k, v in (c.get("by_name") or {}).items():
            by_name[k] = v
    if not by_path and not by_name:
        return None
    return {"by_path": by_path, "by_name": by_name}


merge_checksums = _merge_checksums


def _lookup_checksum(
    checksums: dict[str, dict[str, str]] | None, relative: str, filename: str
) -> str:
    if not checksums:
        return _UNCONFIRMED
    digest = checksums.get("by_path", {}).get(_normalise_checksum_path(relative))
    if digest is None:
        digest = checksums.get("by_name", {}).get(filename)
    return digest if digest else _UNCONFIRMED


# ---------------------------------------------------------------------------
# Input (raw tile) records -- reuse tile_index, with a local fallback
# ---------------------------------------------------------------------------


def _header_text(header: Any, name: str) -> str:
    value = getattr(header, name, None)
    if value is None:
        return _UNCONFIRMED
    text = str(value).strip()
    return text or _UNCONFIRMED


def _header_vertical_crs(header: Any) -> str:
    try:
        crs = header.parse_crs()
    except Exception:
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


def _manual_index_tile(
    path: Path,
    root: Path,
    vertical_status: str,
    checksums: dict[str, dict[str, str]] | None,
    header_only: bool,
) -> dict[str, Any]:
    """Fallback tile record (mirrors ``tile_index._index_tile``) if it is absent."""
    import laspy

    try:
        from . import inspect as _inspect

        decode_crs = _inspect._decode_crs
        creation_date = _inspect._creation_date
        histogram = _inspect._histogram
    except Exception:  # pragma: no cover - inspect is a sibling module

        def decode_crs(header: Any) -> tuple[str, str]:  # type: ignore[no-redef]
            return _UNCONFIRMED, "none"

        def creation_date(header: Any) -> str:  # type: ignore[no-redef]
            return _UNCONFIRMED

        def histogram(values: Any) -> dict[str, int]:  # type: ignore[no-redef]
            result: dict[str, int] = {}
            for value in values:
                result[str(int(value))] = result.get(str(int(value)), 0) + 1
            return result

    path = Path(path)
    with laspy.open(path) as reader:
        header = reader.header
        names = set(header.point_format.dimension_names)
        has_classification = "classification" in names
    crs_string, crs_source = decode_crs(header)
    bounds_crs = _UNCONFIRMED if crs_string == _UNCONFIRMED else crs_string
    try:
        relative = path.relative_to(root).as_posix()
    except ValueError:
        relative = _display_path(path, root)

    class_histogram: dict[str, int] | None = None
    if not header_only and has_classification:
        class_histogram = {}
        with laspy.open(path) as reader:
            for chunk in reader.chunk_iterator(_CHUNK_SIZE):
                for code, count in histogram(chunk.classification).items():
                    class_histogram[code] = class_histogram.get(code, 0) + count
        class_histogram = dict(sorted(class_histogram.items(), key=lambda kv: int(kv[0])))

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
            "creation_date": creation_date(header),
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


def _index_tile(
    path: Path,
    root: Path,
    vertical_status: str,
    checksums: dict[str, dict[str, str]] | None,
    header_only: bool,
) -> dict[str, Any]:
    """Build one raw-tile record, reusing ``tile_index._index_tile`` when present."""
    tile_index_fn = None
    try:
        from . import tile_index as _tile_index

        tile_index_fn = getattr(_tile_index, "_index_tile", None)
    except Exception:
        tile_index_fn = None
    if tile_index_fn is not None:
        return tile_index_fn(path, root, vertical_status, checksums, header_only)
    return _manual_index_tile(path, root, vertical_status, checksums, header_only)


def _input_record(
    path: Path,
    root: Path,
    vertical_status: str,
    checksums: dict[str, dict[str, str]] | None,
    header_only: bool,
) -> dict[str, Any]:
    record = _index_tile(path, root, vertical_status, checksums, header_only)
    # Aliases / manifest-specific flags; the referenced checksum is never
    # computed from the raw file here.
    checksum = record.get("checksum_sha256") or _UNCONFIRMED
    record["checksum_sha256"] = checksum
    record["sha256"] = checksum
    record["immutable"] = True
    record["immutable_source"] = True
    record.setdefault("bounds_crs", record.get("source_crs", _UNCONFIRMED))
    record.setdefault("crs_source", _UNCONFIRMED)
    record.setdefault("acquisition_source_metadata", {})
    record.setdefault(
        "vertical_reference_status",
        {
            "configured": vertical_status,
            "header_vertical_crs": "unknown",
            "note": _VERTICAL_NOTE,
        },
    )
    return record


# ---------------------------------------------------------------------------
# CRS aggregate / resolution / reuse of dtm helpers
# ---------------------------------------------------------------------------


def _crs_aggregate(
    records: Sequence[dict[str, Any]], validated_crs: str | None, configured_crs: str
) -> tuple[dict[str, Any], str]:
    """Aggregate header CRS values; never invent a CRS (D-0014)."""
    all_crs = [str(record.get("source_crs") or _UNCONFIRMED) for record in records]
    distinct = sorted(set(all_crs))
    confirmed = sorted({crs for crs in all_crs if crs != _UNCONFIRMED})
    missing = [
        str(record.get("file") or _UNCONFIRMED)
        for record in records
        if (record.get("source_crs") or _UNCONFIRMED) == _UNCONFIRMED
    ]
    agree = bool(records) and len(confirmed) == 1 and not missing
    if validated_crs:
        derived: str = validated_crs
    elif len(confirmed) == 1:
        derived = confirmed[0]
    elif len(distinct) == 1:
        derived = distinct[0]
    else:
        derived = _UNCONFIRMED

    block: dict[str, Any] = {
        "horizontal": derived,
        "horizontal_crs": derived,
        "configured": configured_crs,
        "configured_horizontal_crs": configured_crs,
        "derived": validated_crs or (derived if derived != _UNCONFIRMED else None),
        "source": "tile header",
        "vertical_component": None,
        "distinct_tile_crs": distinct,
        "distinct": distinct,
        "confirmed": confirmed,
        "agree": agree,
        "missing_or_unknown": missing,
    }
    top_horizontal = configured_crs if configured_crs != _UNCONFIRMED else derived
    return block, top_horizontal


def _validated_horizontal_crs(
    paths: Sequence[Path], records: Sequence[dict[str, Any]]
) -> str | None:
    """Return ``dtm``'s validated CRS, or ``None`` when it cannot be validated."""
    try:
        from . import dtm as _dtm
    except Exception:
        return None
    validate = getattr(_dtm, "_validate_horizontal_crs", None)
    if validate is None:
        return None
    infos: list[dict[str, Any]] | None = None
    tile_infos = getattr(_dtm, "_tile_infos", None)
    if tile_infos is not None:
        try:
            infos = list(tile_infos(paths))
        except Exception:
            infos = None
    if infos is None:
        infos = [
            {
                "file": record.get("file", _UNCONFIRMED),
                "crs": record.get("source_crs", _UNCONFIRMED),
                "crs_source": record.get("crs_source", _UNCONFIRMED),
                "point_count": record.get("point_count", 0),
                "bounds": record.get("bounds", {}),
            }
            for record in records
        ]
    try:
        return str(validate(infos))
    except Exception:  # missing / inconsistent / non-25830: record, do not fail
        return None


def _vertical_reference() -> dict[str, Any]:
    try:
        from . import dtm as _dtm

        block = getattr(_dtm, "VERTICAL_REFERENCE", None)
        if isinstance(block, dict):
            return copy.deepcopy(block)
    except Exception:
        pass
    return copy.deepcopy(_FALLBACK_VERTICAL_REFERENCE)


def _software_versions() -> dict[str, str]:
    try:
        from . import dtm as _dtm

        fn = getattr(_dtm, "_software_versions", None)
        if callable(fn):
            return dict(fn())
    except Exception:
        pass
    versions: dict[str, str] = {"python": sys.version.split()[0]}
    from importlib import metadata

    for name in ("numpy", "scipy", "rasterio", "laspy", "pnoa-preprocessor"):
        try:
            versions[name] = metadata.version(name)
        except Exception:
            versions[name] = _UNCONFIRMED
    return versions


def _resolution_result(
    paths: Sequence[Path],
    config: dict[str, Any],
    header_only: bool,
    errors: list[dict[str, Any]],
) -> tuple[float | None, dict[str, Any] | None, str, str | None]:
    """Return (chosen, decisions, reason, fallback_reason) without failing hard."""
    target, fallback = _resolution_config(config)
    if header_only:
        return (
            None,
            None,
            "header-only (--header-only): point chunks not read; "
            "resolution not computed",
            None,
        )
    if not paths:
        return None, None, "no readable tiles; resolution not computed", None
    try:
        from . import dtm as _dtm

        chosen, decisions = _dtm.choose_resolution(
            list(paths),
            ground_classes=_ground_classes(config),
            target_resolution_m=target,
            fallback_resolution_m=fallback,
        )
    except Exception as exc:
        errors.append(
            {"file": _UNCONFIRMED, "error": str(exc), "context": "choose_resolution"}
        )
        return None, None, f"resolution computation failed: {exc}", None

    chosen_f = float(chosen)
    decisions_dict = decisions if isinstance(decisions, dict) else None
    reason = ""
    if decisions_dict is not None:
        reason = str(decisions_dict.get("reason") or "")
    if not reason:
        reason = (
            f"chosen resolution {chosen_f:g} m"
            if chosen_f == target
            else f"using {chosen_f:g} m fallback (no upsampling)"
        )
    fallback_reason = reason if chosen_f > target else None
    return chosen_f, decisions_dict, reason, fallback_reason


# ---------------------------------------------------------------------------
# Output records
# ---------------------------------------------------------------------------


def _infer_output_type(path: Path) -> str:
    name = Path(path).name.lower()
    if "index" in name:
        return "tile_index"
    if "sidecar" in name:
        return "dtm_sidecar" if "dtm" in name else "sidecar"
    if name.endswith((".tif.json", ".tiff.json")):
        return "dtm_sidecar"
    if Path(path).suffix.lower() in {".tif", ".tiff"} and "dtm" in name:
        return "dtm"
    if Path(path).suffix.lower() == ".json" and "dtm" in name:
        return "dtm_sidecar"
    return "output"


_output_type = _infer_output_type


def _output_record(
    path: Path,
    root: Path,
    errors: list[dict[str, Any]],
    forced_type: str | None = None,
) -> dict[str, Any]:
    path = Path(path).expanduser()
    display = _display_path(path, root)
    exists = path.exists()
    is_file = path.is_file()
    size_bytes: int | None = None
    sha256: str | None = None
    if is_file:
        try:
            size_bytes = int(path.stat().st_size)
        except OSError as exc:
            errors.append({"file": path.name, "error": str(exc), "context": "output_stat"})
        try:
            sha256 = _sha256_file(path)
        except OSError as exc:
            errors.append({"file": path.name, "error": str(exc), "context": "output_sha256"})
    return {
        "path": display,
        "relative_path": display,
        "file": path.name,
        "type": forced_type or _infer_output_type(path),
        "exists": bool(exists),
        "size_bytes": size_bytes,
        "sha256": sha256,
        "checksum_sha256": sha256,
        "immutable": False,
        "immutable_source": False,
    }


def _is_skipped_output(path: Path) -> bool:
    path = Path(path)
    if fnmatch.fnmatch(path.name, "validation_report.*"):
        return True
    if path.name == "_testtmp":
        return True
    return "_testtmp" in path.parts


def _collect_outputs(
    root: Path,
    parsed: dict[str, Any],
    out_path: Path,
    errors: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Explicit outputs first (de-duplicated), then discovered processed/ files."""
    seen: dict[str, dict[str, Any]] = {}
    out_key = _path_key(out_path)

    def add(raw: str | Path, forced_type: str | None) -> None:
        path = Path(raw).expanduser()
        if _is_skipped_output(path):
            return
        key = _path_key(path)
        if key == out_key or key in seen:  # the manifest never hashes itself
            return
        seen[key] = _output_record(path, root, errors, forced_type=forced_type)

    if parsed.get("dtm"):
        add(parsed["dtm"], "dtm")
    if parsed.get("dtm_sidecar"):
        add(parsed["dtm_sidecar"], "dtm_sidecar")
    if parsed.get("index"):
        add(parsed["index"], "tile_index")
    for raw in parsed.get("output") or []:
        add(raw, None)

    processed = root / "processed"
    if processed.is_dir():
        try:
            discovered = sorted(
                (
                    p
                    for p in processed.rglob("*")
                    if p.is_file() and not _is_skipped_output(p)
                ),
                key=lambda p: _display_path(p, root),
            )
        except OSError as exc:
            errors.append(
                {"file": processed.name, "error": str(exc), "context": "output_discovery"}
            )
            discovered = []
        for path in discovered[:_MAX_DISCOVERED_OUTPUTS]:
            add(path, None)

    return sorted(seen.values(), key=lambda record: str(record["path"]))


# ---------------------------------------------------------------------------
# Tile-index / DTM summary blocks
# ---------------------------------------------------------------------------


def _tile_index_block(
    raw_index: str | None, root: Path, errors: list[dict[str, Any]]
) -> dict[str, Any] | None:
    if not raw_index:
        return None
    path = Path(raw_index).expanduser()
    display = _display_path(path, root)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:
        errors.append(
            {"file": path.name, "error": str(exc), "context": "tile_index"}
        )
        return {"path": display}
    if not isinstance(data, dict):
        errors.append(
            {
                "file": path.name,
                "error": "tile index JSON is not an object",
                "context": "tile_index",
            }
        )
        return {"path": display}

    tiles = data.get("tiles") if isinstance(data.get("tiles"), list) else []
    tile_count = data.get("tile_count")
    if tile_count is None:
        tile_count = len(tiles)
    total_points = data.get("total_points")
    if total_points is None:
        total_points = 0
        for tile in tiles:
            if isinstance(tile, dict):
                try:
                    total_points += int(tile.get("point_count") or 0)
                except (TypeError, ValueError):
                    continue
    return {
        "path": display,
        "tile_count": tile_count,
        "total_points": total_points,
    }


def _sidecar_resolution(sidecar: Path | None) -> float | None:
    if sidecar is None or not Path(sidecar).is_file():
        return None
    try:
        data = json.loads(Path(sidecar).read_text(encoding="utf-8"))
    except Exception:
        return None
    if not isinstance(data, dict):
        return None
    for value in (
        data.get("resolution_m"),
        (data.get("grid") or {}).get("resolution_m")
        if isinstance(data.get("grid"), dict)
        else None,
        (data.get("resolution_decisions") or {}).get("chosen_resolution_m")
        if isinstance(data.get("resolution_decisions"), dict)
        else None,
    ):
        try:
            if value is not None:
                return float(value)
        except (TypeError, ValueError):
            continue
    return None


def _dtm_block(
    parsed: dict[str, Any],
    outputs: Sequence[dict[str, Any]],
    root: Path,
    chosen_resolution_m: float | None,
) -> dict[str, Any] | None:
    dtm_path: Path | None = Path(parsed["dtm"]).expanduser() if parsed.get("dtm") else None
    if dtm_path is None:
        for record in outputs:
            if record.get("type") == "dtm":
                raw = str(record["path"])
                candidate = Path(raw)
                dtm_path = candidate if candidate.is_absolute() else root / candidate
                break

    sidecar_path: Path | None = (
        Path(parsed["dtm_sidecar"]).expanduser() if parsed.get("dtm_sidecar") else None
    )
    if sidecar_path is None and dtm_path is not None:
        sidecar_path = Path(str(dtm_path) + ".json")

    if dtm_path is None and sidecar_path is None:
        return None

    resolution_m = _sidecar_resolution(sidecar_path)
    if resolution_m is None:
        resolution_m = chosen_resolution_m
    return {
        "path": _display_path(dtm_path, root) if dtm_path is not None else None,
        "exists": bool(dtm_path is not None and dtm_path.is_file()),
        "sidecar_path": _display_path(sidecar_path, root)
        if sidecar_path is not None
        else None,
        "resolution_m": resolution_m,
    }


def _iter_tiles(inputs: Sequence[str], default_dir: Path) -> list[Path]:
    """Reuse ``inspect._iter_tiles`` when available (see tile_index/dtm)."""
    try:
        from . import inspect as _inspect

        return list(_inspect._iter_tiles(list(inputs), default_dir))
    except Exception:  # pragma: no cover - inspect is a sibling module
        suffixes = {".laz", ".las"}
        candidates = list(inputs) or [str(default_dir)]
        found: list[Path] = []
        for raw in candidates:
            path = Path(raw).expanduser()
            if path.is_dir():
                found.extend(
                    child
                    for child in sorted(path.iterdir(), key=lambda p: p.name)
                    if child.is_file() and child.suffix.lower() in suffixes
                )
            elif path.is_file() and path.suffix.lower() in suffixes:
                found.append(path)
        return found


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


def run(root: Path, config: dict, argv: list[str]) -> int:
    """Write the provenance manifest under ``root`` and emit it as JSON.

    Writes to ``--out`` (default ``<root>/processed/metadata/manifest.json``)
    and always prints the payload to stdout.  Returns 0 on success, 1 on
    partial (runtime) errors recorded in ``errors``, and 2 on argument,
    validation or write errors.
    """
    root = Path(root).expanduser()
    if not isinstance(config, dict):
        config = {}
    try:
        parsed = _parse_args(list(argv))
    except ValueError as exc:
        print(f"pnoa_preprocessor manifest: {exc}", file=sys.stderr)
        return 2
    if parsed is None:
        print(_usage())
        return 0

    dataset = _section(config, "dataset")
    processing = _section(config, "processing")
    configured_crs_value = _first_value(
        [dataset, processing, config], ("horizontal_crs", "crs")
    )
    configured_crs = str(configured_crs_value) if configured_crs_value else _UNCONFIRMED
    configured_vertical_value = _first_value(
        [dataset, config], ("vertical_reference_status", "vertical_status")
    )
    configured_vertical = (
        str(configured_vertical_value) if configured_vertical_value else _UNCONFIRMED
    )
    source_product_value = _first_value(
        [dataset, processing, config], ("source_product", "product")
    )
    source_product = str(source_product_value) if source_product_value else _UNCONFIRMED
    dataset_name_value = _first_value([dataset, config], ("name",))
    dataset_name = str(dataset_name_value) if dataset_name_value else _UNCONFIRMED

    target_resolution_m, fallback_resolution_m = _resolution_config(config)

    checksums: dict[str, dict[str, str]] | None = None
    if parsed["checksums"] is not None:
        checksum_path = Path(parsed["checksums"]).expanduser()
        if not checksum_path.is_file():
            print(
                f"pnoa_preprocessor manifest: checksums file not found: {checksum_path}",
                file=sys.stderr,
            )
            return 2
        try:
            checksums = _load_checksums(checksum_path)
        except OSError as exc:
            print(
                f"pnoa_preprocessor manifest: cannot read checksums {checksum_path}: {exc}",
                file=sys.stderr,
            )
            return 2
    else:
        candidates = [
            root / "raw" / "SHA256SUMS",
            root / "raw" / "elevation" / "SHA256SUMS",
        ]
        loaded = []
        for cp in candidates:
            if cp.is_file():
                try:
                    loaded.append(_load_checksums(cp))
                except OSError:
                    pass
        checksums = _merge_checksums(*loaded)

    default_dir = root / "raw" / "laz"
    inputs = parsed["inputs"]
    if not inputs and not default_dir.is_dir():
        print(
            f"pnoa_preprocessor manifest: raw tile directory not found: {default_dir}",
            file=sys.stderr,
        )
        return 2

    paths = sorted(
        _iter_tiles(inputs, default_dir), key=lambda p: (p.name, str(p))
    )
    if not paths:
        where = ", ".join(inputs) if inputs else str(default_dir)
        print(
            f"pnoa_preprocessor manifest: no .laz/.las tiles found in {where}",
            file=sys.stderr,
        )
        return 2

    errors: list[dict[str, Any]] = []
    paired: list[tuple[Path, dict[str, Any]]] = []
    for path in paths:
        try:
            record = _input_record(
                path,
                root,
                configured_vertical,
                checksums,
                bool(parsed["header_only"]),
            )
            paired.append((path, record))
        except Exception as exc:  # name the tile; keep manifesting the rest
            errors.append({"file": path.name, "error": str(exc)})
            print(
                f"pnoa_preprocessor manifest: {path.name}: {exc}", file=sys.stderr
            )
    records = [record for _, record in paired]
    successful_paths = [path for path, _ in paired]

    validated_crs = _validated_horizontal_crs(successful_paths, records)
    crs_block, horizontal_crs = _crs_aggregate(records, validated_crs, configured_crs)

    resolution_m, decisions, resolution_reason, fallback_reason = _resolution_result(
        successful_paths, config, bool(parsed["header_only"]), errors
    )

    out_path = (
        Path(parsed["out"]).expanduser()
        if parsed["out"] is not None
        else root / "processed" / "metadata" / "manifest.json"
    )
    outputs = _collect_outputs(root, parsed, out_path, errors)
    tile_index_block = _tile_index_block(parsed.get("index"), root, errors)
    dtm_block = _dtm_block(parsed, outputs, root, resolution_m)

    created_at = datetime.now(timezone.utc).isoformat()
    safe_config = _json_safe(config)
    vertical_reference = _vertical_reference()

    report: dict[str, Any] = {
        "format": _MANIFEST_FORMAT,
        "root": str(root),
        "created_at": created_at,
        "command": "manifest",
        "dataset": {
            "name": dataset_name,
            "source_product": source_product,
            "horizontal_crs": configured_crs,
            "vertical_reference_status": configured_vertical,
        },
        "inputs": records,
        "outputs": outputs,
        "crs": crs_block,
        "horizontal_crs": horizontal_crs,
        "vertical_reference_status": configured_vertical,
        "vertical_reference": vertical_reference,
        "resolution_m": resolution_m,
        "chosen_resolution_m": resolution_m,
        "target_resolution_m": float(target_resolution_m),
        "fallback_resolution_m": float(fallback_resolution_m),
        "resolution_reason": resolution_reason,
        "fallback_reason": fallback_reason,
        "resolution_decisions": decisions,
        "resolution": {
            "chosen_resolution_m": resolution_m,
            "target_resolution_m": float(target_resolution_m),
            "fallback_resolution_m": float(fallback_resolution_m),
            "reason": resolution_reason,
            "fallback_reason": fallback_reason,
            "decisions": decisions,
        },
        "provenance": {
            "software": _software_versions(),
            "config": safe_config,
            "config_fingerprint": _config_fingerprint(config),
            "decisions": list(_DECISIONS),
            "source_product": source_product,
            "created_at": created_at,
            "inputs_count": len(records),
            "outputs_count": len(outputs),
            "originals_immutable": True,
        },
        "originals_immutable": True,
        "immutability_note": _IMMUTABILITY_NOTE,
        "tile_index": tile_index_block,
        "dtm": dtm_block,
        "counts": {"inputs": len(records), "outputs": len(outputs)},
        "errors": errors,
    }

    payload = json.dumps(report, indent=2, sort_keys=True)
    try:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(payload + "\n", encoding="utf-8")
    except OSError as exc:
        print(
            f"pnoa_preprocessor manifest: cannot write {out_path}: {exc}",
            file=sys.stderr,
        )
        return 2

    print(payload)
    return 1 if errors else 0

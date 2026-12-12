"""Córdoba PNOA LiDAR point-cloud provider: the raw classified LAZ tiles for the Córdoba pilot area.

The tiles are read from the local data root through its tile index (`processed/metadata/tile_index.json`, with
fallbacks under `processed/` and the data root itself): `tiles()` lists the indexed tiles intersecting a bbox and
`read_near()` reads a whole tile with core/laz.py and keeps the points within `band` m of the line. There is no
remote fallback. The full Points (x, y, z, intensity, classification, last_return) are preserved, never ground-only.

Coverage is reported only where the tile index exists and holds at least one tile (the prepared data exist).

Licence: Orden FOM/2807/2015 (compatible with CC BY 4.0; D-0036).
"""

from __future__ import annotations

import json
import os
from pathlib import Path

import numpy as np

from ...core import laz
from ...core.area import Area
from ...core.copc import Points
from ...core.registry import SourceInfo, register

CRS = "EPSG:25830"
ENVELOPE = (-4.8, 38.15, -4.7, 38.22)  # Córdoba pilot area (WGS84)

_DATA_ROOT_OVERRIDE: Path | str | None = None

_UNCONFIRMED_CRS = {"", "UNCONFIRMED", "UNKNOWN", "NONE", "NULL"}


class CordobaPnoaPointCloud:
    info = SourceInfo(
        id="cordoba_pnoa",
        kind="pointcloud",
        title="PNOA LiDAR point cloud (Córdoba, 3rd coverage)",
        coverage="Córdoba pilot area (EPSG:25830), only where a prepared tile index exists under the data root",
        licence="Orden FOM/2807/2015 (compatible with CC BY 4.0)",
        attribution=(
            "LiDAR-PNOA-cob3 - 2022-2025 © Organismo Autónomo Centro Nacional de Información Geográfica (CNIG), "
            "Calle General Ibáñez de Ibero, 3, 28003 Madrid, NIF ES Q2817024I, NIPO 798-20-071-1, "
            "DOI 10.7419/162.09.2020 (Orden FOM/2807/2015, compatible with CC BY 4.0)"
        ),
        url="https://pnoa.ign.es/pnoa-lidar/productos-a-descarga",
        country="ES",
        region="",
        envelope=ENVELOPE,
        crs=CRS,
        density=8.0,
        classes=(2, 3, 4, 5, 6),
    )

    def __init__(self, data_root: Path | str | None = None, index_path: Path | str | None = None) -> None:
        self._data_root: Path | None = Path(data_root).expanduser() if data_root else None
        self._index_path_override: Path | None = Path(index_path).expanduser() if index_path else None

    @property
    def data_root(self) -> Path:
        """The data root: instance override, then _DATA_ROOT_OVERRIDE, then PNOA_DATA_ROOT /
        ACRMG_PNOA_DATA_ROOT, then ~/data/cordoba_pnoa."""
        if self._data_root is not None:
            return self._data_root
        if _DATA_ROOT_OVERRIDE:
            return Path(_DATA_ROOT_OVERRIDE).expanduser()
        for var in ("PNOA_DATA_ROOT", "ACRMG_PNOA_DATA_ROOT"):
            value = os.environ.get(var)
            if value:
                return Path(value).expanduser()
        return Path.home() / "data" / "cordoba_pnoa"

    @data_root.setter
    def data_root(self, value: Path | str | None) -> None:
        self._data_root = Path(value).expanduser() if value else None

    def _primary_index_path(self) -> Path:
        if self._index_path_override is not None:
            return Path(self._index_path_override).expanduser()
        return self.data_root / "processed" / "metadata" / "tile_index.json"

    def _index_candidates(self) -> list[Path]:
        candidates: list[Path] = []
        if self._index_path_override is not None:
            candidates.append(Path(self._index_path_override).expanduser())
        candidates.extend(
            [
                self.data_root / "processed" / "metadata" / "tile_index.json",
                self.data_root / "processed" / "tile_index.json",
                self.data_root / "tile_index.json",
            ]
        )
        seen: set[Path] = set()
        unique: list[Path] = []
        for candidate in candidates:
            if candidate not in seen:
                seen.add(candidate)
                unique.append(candidate)
        return unique

    def _index_path(self) -> Path:
        for candidate in self._index_candidates():
            if candidate.exists():
                return candidate
        return self._primary_index_path()

    def _load_index(self) -> list[dict]:
        """The tile records of the tile index (`tiles` key), or [] when it is missing or unparseable."""
        path = self._index_path()
        if not path.exists():
            return []
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except Exception:  # noqa: BLE001 - a broken index means no prepared tiles, not a crash in covers()
            return []
        if isinstance(data, list):
            records = data
        elif isinstance(data, dict):
            tiles = data.get("tiles") or []
            records = list(tiles.values()) if isinstance(tiles, dict) else tiles
        else:
            return []
        return [rec for rec in records if isinstance(rec, dict)]

    def _laz_path(self, rec: dict) -> Path:
        """The LAZ file of a tile record: data_root / relative_path when it exists, else data_root/raw/laz/<file>."""
        relative = rec.get("relative_path") or rec.get("path")
        if relative:
            candidate = self.data_root / str(relative)
            if candidate.exists():
                return candidate
            file_name = rec.get("file") or Path(str(relative)).name
            if file_name:
                return self.data_root / "raw" / "laz" / str(file_name)
            return candidate
        file_name = rec.get("file")
        if file_name:
            return self.data_root / "raw" / "laz" / str(file_name)
        tile_id = rec.get("tile_id")
        if tile_id:
            name = str(tile_id)
            suffix = name if name.lower().endswith((".laz", ".las")) else f"{name}.laz"
            return self.data_root / "raw" / "laz" / suffix
        return self.data_root / "raw" / "laz"

    @staticmethod
    def _record_bounds(rec: dict) -> tuple[float, float, float, float] | None:
        """A record's bounds as (minx, miny, maxx, maxy), from its `bounds` (dict or sequence) or its own keys."""
        raw = rec.get("bounds") if isinstance(rec, dict) else None
        sources: list[dict] = []
        if isinstance(raw, dict):
            sources.append(raw)
        if isinstance(rec, dict):
            sources.append(rec)
        for src in sources:
            for keys in (
                ("min_x", "min_y", "max_x", "max_y"),
                ("minx", "miny", "maxx", "maxy"),
                ("x_min", "y_min", "x_max", "y_max"),
                ("west", "south", "east", "north"),
                ("left", "bottom", "right", "top"),
            ):
                if all(k in src for k in keys):
                    try:
                        return tuple(float(src[k]) for k in keys)  # type: ignore[return-value]
                    except (TypeError, ValueError):
                        continue
        if isinstance(raw, (list, tuple)) and len(raw) >= 4:
            try:
                return tuple(float(v) for v in raw[:4])  # type: ignore[return-value]
            except (TypeError, ValueError):
                return None
        return None

    @staticmethod
    def _source_crs_ok(rec: dict) -> bool:
        """False only when source_crs is confirmed (not UNCONFIRMED/unknown) and is not EPSG:25830."""
        value = rec.get("source_crs")
        if value is None:
            value = rec.get("crs")
        if value is None:
            return True
        text = str(value).strip().upper()
        if text in _UNCONFIRMED_CRS:
            return True
        return "25830" in text

    def _record_for_tile(self, tile_url: str) -> dict | None:
        """The index record a tile_url (a path from tiles(), a file name or a tile id) refers to, if any."""
        needle = str(tile_url)
        name = Path(needle).name
        stem = Path(needle).stem
        for rec in self._load_index():
            candidates = {
                str(rec.get("file") or ""),
                str(rec.get("tile_id") or ""),
                str(rec.get("relative_path") or ""),
                str(rec.get("path") or ""),
                str(self._laz_path(rec)),
                self._laz_path(rec).name,
                self._laz_path(rec).stem,
            }
            if needle in candidates or (name and name in candidates) or (stem and stem in candidates):
                return rec
        return None

    def _resolve_tile_path(self, tile_url: str) -> Path:
        path = Path(str(tile_url))
        if path.exists():
            return path
        rec = self._record_for_tile(tile_url)
        if rec is not None:
            return self._laz_path(rec)
        if path.name:
            for candidate in (self.data_root / path, self.data_root / "raw" / "laz" / path.name):
                if candidate.exists():
                    return candidate
        return path if path.is_absolute() else self.data_root / path

    def covers(self, area: Area) -> bool:
        return self.info.covers(area) and self._index_path().exists() and bool(self._load_index())

    def fetch(self, area: Area, out_dir: Path) -> Path:
        raise NotImplementedError(
            "the point cloud is read along the road only: process/pointcloud.py, process/scenery.py"
        )

    def tiles(self, bbox: tuple[float, float, float, float], cache: Path) -> list[dict]:
        """The indexed LAZ tiles whose bounds intersect bbox (in EPSG:25830): [{"name", "url", "tile_id", "bounds"}].

        Tiles whose source_crs is confirmed and is not EPSG:25830 are skipped; unconfirmed CRS tiles are kept.
        `cache` is unused: the files are local, under the data root.
        """
        minx, miny, maxx, maxy = (float(v) for v in bbox[:4])
        out = []
        for rec in self._load_index():
            if not self._source_crs_ok(rec):
                continue
            bounds = self._record_bounds(rec)
            intersects = bounds is None or (
                bounds[0] <= maxx and bounds[2] >= minx and bounds[1] <= maxy and bounds[3] >= miny
            )
            if not intersects:
                continue
            path = self._laz_path(rec)
            tile_id = rec.get("tile_id") or (Path(str(rec["file"])).stem if rec.get("file") else path.stem)
            out.append(
                {
                    "name": rec.get("tile_id") or rec.get("file") or path.name,
                    "url": str(path),
                    "tile_id": tile_id,
                    "bounds": rec.get("bounds"),
                }
            )
        return out

    def read_near(self, tile_url: str, pts: np.ndarray, band: float, cache: Path) -> tuple[Points, dict]:
        """The tile's points within `band` m of any of the points, read whole with core/laz.py (the files are
        local, so `cache` is unused). A missing file, no points to look near, or a tile whose indexed bounds come
        nowhere within `band` of the points reads nothing (chunks 0)."""
        cost = {"chunks": 0, "requests": 0, "bytes": 0, "cached": 0}
        arr = np.asarray(pts, dtype=float) if pts is not None else np.empty((0, 2))
        if arr.size == 0:
            return Points.concat([]), cost
        if arr.ndim == 1:
            if arr.size != 2:
                return Points.concat([]), cost
            arr = arr.reshape(1, 2)
        path = self._resolve_tile_path(tile_url)
        if not path.exists():
            return Points.concat([]), cost
        rec = self._record_for_tile(tile_url)
        if rec is not None:
            bounds = self._record_bounds(rec)
            if bounds is not None:
                dx = np.maximum(np.maximum(bounds[0] - arr[:, 0], arr[:, 0] - bounds[2]), 0)
                dy = np.maximum(np.maximum(bounds[1] - arr[:, 1], arr[:, 1] - bounds[3]), 0)
                if not (np.hypot(dx, dy) <= band).any():
                    return Points.concat([]), cost
        return laz.near(laz.read(path), arr, band), {"chunks": 1, "requests": 0, "bytes": 0, "cached": 1}


CordobaPnoa = CordobaPnoaPointCloud

register(CordobaPnoaPointCloud())

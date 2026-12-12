"""Córdoba PNOA LiDAR terrain provider: the prepared DTM for the Córdoba pilot area.

The DTM is read from the local data root (`processed/terrain/*.tif` with "dtm" in the stem) and warped onto the
requested grid with core/warp.py. There is no remote fallback and no upsampling beyond the DTM's native resolution.

Licence: Orden FOM/2807/2015 (compatible with CC BY 4.0; D-0036).
"""

from __future__ import annotations

import os
from pathlib import Path

import rasterio

from ...core import warp
from ...core.area import Area
from ...core.registry import SourceInfo, register

CRS = "EPSG:25830"
ENVELOPE = (-4.8, 38.15, -4.7, 38.22)  # Córdoba pilot area (WGS84)

_DATA_ROOT_OVERRIDE: Path | str | None = None


class CordobaPnoaTerrain:
    info = SourceInfo(
        id="cordoba_pnoa",
        kind="terrain",
        title="PNOA LiDAR DTM (Córdoba, 3rd coverage)",
        coverage="Córdoba pilot area (EPSG:25830), only where a prepared DTM exists under the data root",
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
    )

    def __init__(self, data_root: Path | str | None = None) -> None:
        self._data_root: Path | None = Path(data_root).expanduser() if data_root else None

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

    @property
    def _terrain_dir(self) -> Path:
        return self.data_root / "processed" / "terrain"

    def _dtm_candidates(self) -> list[Path]:
        terrain_dir = self._terrain_dir
        if not terrain_dir.is_dir():
            return []
        return sorted(
            p
            for p in terrain_dir.iterdir()
            if p.is_file() and p.suffix.lower() == ".tif" and "dtm" in p.stem.lower()
        )

    def _find_dtm_with_res(self) -> tuple[Path, float]:
        candidates = self._dtm_candidates()
        if not candidates:
            raise RuntimeError(
                f"no prepared PNOA DTM found under {self._terrain_dir} "
                "(expected a *.tif with 'dtm' in its stem); run the PNOA preprocessing first"
            )
        best: tuple[tuple[float, int, str], Path, float] | None = None
        for path in candidates:
            with rasterio.open(path) as src:
                native_res = float(src.res[0])
            # Finest native resolution first; on a tie, "dtm.tif" first, then name for determinism.
            key = (native_res, 0 if path.name.lower() == "dtm.tif" else 1, path.name)
            if best is None or key < best[0]:
                best = (key, path, native_res)
        assert best is not None  # candidates is non-empty
        return best[1], best[2]

    def _find_dtm(self) -> Path:
        return self._find_dtm_with_res()[0]

    def covers(self, area: Area) -> bool:
        return self.info.covers(area) and bool(self._dtm_candidates())

    def fetch(self, area: Area, out_dir: Path) -> Path:
        out = Path(out_dir) / "cordoba_pnoa.tif"
        return self.fetch_bbox(area.projected_bbox(), area.resolution, out, area.crs, quiet=False)

    def fetch_bbox(
        self,
        bbox: tuple[float, float, float, float],
        res: float,
        out: Path,
        crs: str = CRS,
        quiet: bool = True,
    ) -> Path:
        dtm, native_res = self._find_dtm_with_res()
        if crs != CRS:
            raise ValueError(f"Cordoba PNOA terrain is served in {CRS}, not {crs}")
        if res < native_res - 1e-9:
            raise ValueError(
                f"requested resolution {res} m is finer than the native DTM resolution {native_res} m; "
                "upsampling is not allowed"
            )
        if not quiet:
            print(f"Cordoba PNOA DTM {dtm} (native {native_res} m) at {res} m in {crs}")
        out_path = Path(out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        return warp.write_grid([dtm], bbox, res, crs, out_path)


CordobaPnoa = CordobaPnoaTerrain

register(CordobaPnoaTerrain())

"""Configuration loading for the PNOA preprocessor.

The keys follow SPEC 11 (dataset / processing / pilot / validation). Defaults
below are the documented starting values, not hard-coded assumptions: a config
file may override any of them, and callers must reconcile pilot buffers with
the actual ACR scenario settings.
"""

from __future__ import annotations

from copy import deepcopy
from pathlib import Path
from typing import Any

import yaml

DEFAULT_CONFIG: dict[str, Any] = {
    "dataset": {
        "name": "cordoba_pnoa_pilot",
        # Filled from --root / config; kept null so we never invent a path.
        "root": None,
        "horizontal_crs": "EPSG:25830",
        "vertical_reference_status": "verify",
        "source_product": "PNOA_LIDAR_THIRD_COVERAGE",
    },
    "processing": {
        "target_dtm_resolution_m": 0.5,
        "fallback_dtm_resolution_m": 1.0,
        "canopy_resolution_m": 1.0,
        "intensity_resolution_m": 0.5,
        "ground_class_codes": [2],
        "preserve_original_laz": True,
        "create_ground_laz": True,
        "create_classified_laz": True,
        "create_intensity_count_raster": True,
        "raster_format": "GTiff",
        "create_cog": True,
    },
    "pilot": {
        # D-0028: the human-approved pilot route, not the SPEC 11 sample name.
        "route_file": "./pilot/espiel_ss4.route.geojson",
        "corridor_buffer_m": 60,
        "tile_buffer_m": 100,
    },
    "validation": {
        "require_known_vertical_reference": True,
        "fail_on_missing_crs": True,
        "fail_on_raster_misalignment": True,
    },
}


def _deep_merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    """Recursively merge ``override`` into ``base`` and return ``base``."""
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(base.get(key), dict):
            _deep_merge(base[key], value)
        else:
            base[key] = value
    return base


def load_config(path: str | Path | None = None) -> dict[str, Any]:
    """Return the built-in defaults merged with the YAML file at ``path``.

    A missing/empty ``path`` is not an error at this layer: the CLI decides
    whether to warn (it does, to stderr). Unknown keys are preserved so future
    stages can read them without a schema migration.
    """
    config = deepcopy(DEFAULT_CONFIG)
    if path is None:
        return config
    config_path = Path(path).expanduser()
    if not config_path.is_file():
        return config
    loaded = yaml.safe_load(config_path.read_text(encoding="utf-8")) or {}
    if not isinstance(loaded, dict):
        raise ValueError(f"config {config_path} must contain a YAML mapping at the top level")
    return _deep_merge(config, loaded)

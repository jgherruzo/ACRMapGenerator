"""D-0016 isolation: the PNOA preprocessor keeps its deps out of ACR core.

Parses both real ``pyproject.toml`` files (stdlib ``tomllib`` only) so the
preprocessing-only dependencies cannot silently leak into the runtime package.
"""

from __future__ import annotations

import re
import tomllib
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]

_PREPROCESSOR_DEPS = {"acr-map-generator", "laspy", "pyyaml"}
_PREPROCESSOR_ONLY = {"laspy", "pyyaml", "pdal", "gdal"}
_ROOT_CORE = {"numpy", "pyproj", "lazrs"}


def _names(requirements):
    """Normalized distribution names, ignoring version specs and extras."""
    names = set()
    for req in requirements:
        name = re.split(r"[<>=!~;\[\] ]", req.strip(), maxsplit=1)[0]
        names.add(name.lower().replace("_", "-"))
    return names


def _min_version(requirements, package):
    """Return the ``>=`` lower bound for ``package`` as a tuple, or None."""
    for req in requirements:
        if _names([req]) != {package}:
            continue
        match = re.search(r">=\s*([0-9]+(?:\.[0-9]+)*)", req)
        if match:
            return tuple(int(part) for part in match.group(1).split("."))
    return None


def test_preprocessor_pyproject_isolated():
    pre = tomllib.loads(
        (REPO / "tools" / "pnoa_preprocessor" / "pyproject.toml").read_text(encoding="utf-8")
    )

    deps = pre["project"]["dependencies"]
    assert _names(deps) == _PREPROCESSOR_DEPS
    for forbidden in ("numpy", "pyproj", "pdal", "gdal"):
        assert forbidden not in _names(deps)

    source = pre["tool"]["uv"]["sources"]["acr-map-generator"]
    assert source["path"] == "../.."
    assert source["editable"] is True

    dev = pre["dependency-groups"]["dev"]
    pytest_min = _min_version(dev, "pytest")
    assert pytest_min is not None, dev
    assert pytest_min >= (9, 2)

    assert pre["build-system"]["build-backend"] == "uv_build"

    root = tomllib.loads((REPO / "pyproject.toml").read_text(encoding="utf-8"))
    root_names = _names(root["project"]["dependencies"])
    assert _ROOT_CORE <= root_names
    assert not (_PREPROCESSOR_ONLY & root_names)

"""PNOA LiDAR/terrain preprocessing for ACRMapGenerator.

This package is intentionally isolated from ACR's runtime (D-0016): its
laspy/rasterio/pyproj dependencies are installed only in the PNOA venv.
"""

__version__ = "0.1.0"

__all__ = ["__version__"]

#!/usr/bin/env python3
"""Thin CLI wrapper: `seams` (DTM seam check)."""
from __future__ import annotations

import sys

from pnoa_preprocessor.cli import main

if __name__ == "__main__":
    raise SystemExit(main(["seams", *sys.argv[1:]]))

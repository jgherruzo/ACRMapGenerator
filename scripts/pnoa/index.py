#!/usr/bin/env python3
"""Thin CLI wrapper: `index` (build raw-tile spatial index)."""
from __future__ import annotations

import sys

from pnoa_preprocessor.cli import main

if __name__ == "__main__":
    raise SystemExit(main(["index", *sys.argv[1:]]))

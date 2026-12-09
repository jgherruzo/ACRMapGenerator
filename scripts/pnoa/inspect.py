#!/usr/bin/env python3
"""Thin CLI wrapper: `inspect` (see pnoa_preprocessor.inspect)."""
from __future__ import annotations

import sys

from pnoa_preprocessor.cli import main

if __name__ == "__main__":
    raise SystemExit(main(["inspect", *sys.argv[1:]]))

#!/usr/bin/env python3
"""Thin CLI wrapper: `dsm` (not implemented yet; exits 2)."""
from __future__ import annotations

import sys

from pnoa_preprocessor.cli import main

if __name__ == "__main__":
    raise SystemExit(main(["dsm", *sys.argv[1:]]))

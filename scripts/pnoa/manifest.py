#!/usr/bin/env python3
"""Thin CLI wrapper for the `manifest` subcommand."""
from __future__ import annotations

import sys

from pnoa_preprocessor.cli import main

if __name__ == "__main__":
    raise SystemExit(main(["manifest", *sys.argv[1:]]))

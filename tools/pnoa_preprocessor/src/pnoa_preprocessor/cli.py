"""Command-line entry point for the PNOA preprocessing package.

The human-owned runner invokes::

    python -m pnoa_preprocessor.cli <sub> --root <PNOA_DATA_ROOT> \\
        --config <PNOA_CONFIG> [sub args]

so ``<sub>`` is the first argument, ``--root``/``--config`` may appear in any
order after it, and everything else is passed through to the subcommand.
Implemented subcommands run real logic; others are explicit "not implemented"
stubs that exit 2 (never a fake success).
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Sequence

from .config import load_config

SUBCOMMANDS: tuple[str, ...] = (
    "inspect",
    "manifest",
    "preprocess",
    "dtm",
    "dsm",
    "canopy",
    "intensity",
    "index",
    "validate",
    "compare",
    "seams",
)

_IMPLEMENTED: frozenset[str] = frozenset({"inspect", "index", "dtm", "manifest", "validate", "compare", "seams"})


def _usage(stream) -> None:
    print(f"usage: python -m pnoa_preprocessor.cli {{{'|'.join(SUBCOMMANDS)}}}", file=stream)
    print("         --root <data_root> [--config <config.yaml>] [subcommand args]", file=stream)


def _split_globals(tokens: Sequence[str]) -> tuple[str | None, str | None, list[str]]:
    """Separate the shared ``--root``/``--config`` options from sub args."""
    root: str | None = None
    config: str | None = None
    extra: list[str] = []
    i = 0
    while i < len(tokens):
        token = tokens[i]
        if token == "--root":
            if i + 1 >= len(tokens):
                raise ValueError("--root requires a value")
            root = tokens[i + 1]
            i += 2
        elif token == "--config":
            if i + 1 >= len(tokens):
                raise ValueError("--config requires a value")
            config = tokens[i + 1]
            i += 2
        elif token.startswith("--root="):
            root = token.split("=", 1)[1]
            i += 1
        elif token.startswith("--config="):
            config = token.split("=", 1)[1]
            i += 1
        else:
            extra.append(token)
            i += 1
    return root, config, extra


def _resolve_root(cli_root: str | None, config: dict) -> Path | None:
    if cli_root:
        return Path(cli_root).expanduser()
    config_root = (config.get("dataset") or {}).get("root")
    if config_root:
        return Path(config_root).expanduser()
    return None


def main(argv: Sequence[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)

    if not argv:
        _usage(sys.stderr)
        return 2
    if argv[0] in ("-h", "--help"):
        _usage(sys.stdout)
        return 0

    subcommand = argv[0]
    if subcommand not in SUBCOMMANDS:
        print(f"pnoa_preprocessor: unknown subcommand {subcommand!r}", file=sys.stderr)
        _usage(sys.stderr)
        return 2

    try:
        root_arg, config_arg, extra = _split_globals(argv[1:])
    except ValueError as exc:
        print(f"pnoa_preprocessor: {exc}", file=sys.stderr)
        return 2

    if config_arg and not Path(config_arg).expanduser().is_file():
        print(
            f"pnoa_preprocessor: config {config_arg} not found; using built-in defaults",
            file=sys.stderr,
        )
    config = load_config(config_arg)

    root = _resolve_root(root_arg, config)
    if root is None:
        print(
            "pnoa_preprocessor: no data root (pass --root or set dataset.root)",
            file=sys.stderr,
        )
        return 2

    if subcommand not in _IMPLEMENTED:
        print(
            f"pnoa_preprocessor: subcommand {subcommand!r} is not implemented yet",
            file=sys.stderr,
        )
        return 2

    if subcommand == "inspect":
        from .inspect import run as run_inspect

        return run_inspect(root=root, config=config, argv=extra)

    if subcommand == "dtm":
        from .dtm import run as run_dtm

        return run_dtm(root=root, config=config, argv=extra)

    if subcommand == "manifest":
        from .manifest import run as run_manifest

        return run_manifest(root=root, config=config, argv=extra)

    if subcommand == "validate":
        from .validate import run as run_validate

        return run_validate(root=root, config=config, argv=extra)

    if subcommand == "compare":
        from .compare import run as run_compare

        return run_compare(root=root, config=config, argv=extra)

    if subcommand == "seams":
        from .seams import run as run_seams

        return run_seams(root=root, config=config, argv=extra)

    from .tile_index import run as run_index

    return run_index(root=root, config=config, argv=extra)


if __name__ == "__main__":
    raise SystemExit(main())

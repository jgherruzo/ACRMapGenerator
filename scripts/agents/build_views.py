#!/usr/bin/env python3
"""Rebuild the agents' reading views from the sealed spec and the ledger.

  python3 scripts/agents/build_views.py          # write docs/pnoa/packs/*.md and docs/pnoa/views/*.md
  python3 scripts/agents/build_views.py --check  # report STALE views, write nothing

The spec and the ledger stay whole and auditable; agents read these small views
instead. Views carry the sha256 of their sources and are never normative.
spec-keeper runs this after every ledger append; the director after a phase gate.
It writes views only: never the policy, the OpenCode config or agent files.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import agentlib as al  # noqa: E402


def stale_views(policy: dict, root: Path) -> list:
    stale = []
    for rel, expected in al.view_files(policy, root).items():
        path = root / rel
        if not path.exists():
            stale.append((rel, "missing"))
            continue
        current = path.read_text(encoding="utf-8")
        if current == expected:
            continue
        old_src = al.view_sources(current)
        changed = [s for s, h in old_src.items() if (root / s).exists() and al.sha256_file(root / s) != h]
        stale.append((rel, "source changed: " + ", ".join(changed) if changed else "content differs"))
    return stale


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", type=Path, default=al.ROOT)
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args(argv)
    root = args.root.resolve()
    policy = al.load_policy(root)
    if args.check:
        stale = stale_views(policy, root)
        for rel, why in stale:
            print(f"STALE {rel}: {why}")
        print(f"{len(stale)} stale views")
        return 1 if stale else 0
    written = 0
    for rel, content in al.view_files(policy, root).items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        if not path.exists() or path.read_text(encoding="utf-8") != content:
            path.write_text(content, encoding="utf-8")
            written += 1
            print(f"wrote {rel}")
    print(f"views up to date ({written} rewritten)")
    return 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""Generate every team file from agents/policy/agent_policy.json (lesson P1).

Usage (human only; agents cannot edit the policy or the generated files):
  python3 scripts/agents/gen_agents.py                 # regenerate
  python3 scripts/agents/gen_agents.py --set DATA_ROOT=/data/cordoba_pnoa
  python3 scripts/agents/gen_agents.py --tier coder=opencode/glm-5.3-flash-free

--set changes a variable, --tier swaps a tier's model (e.g. when a free model
disappears). Both write the policy first and then regenerate.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import agentlib as al  # noqa: E402


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", type=Path, default=al.ROOT)
    ap.add_argument("--set", action="append", default=[], metavar="VAR=VALUE")
    ap.add_argument("--tier", action="append", default=[], metavar="TIER=MODEL")
    args = ap.parse_args(argv)
    root = args.root.resolve()

    policy = al.load_policy(root)
    changed = False
    for item in args.set:
        key, _, value = item.partition("=")
        if key not in policy["variables"]:
            print(f"error: unknown variable {key}", file=sys.stderr)
            return 2
        policy["variables"][key] = value
        changed = True
    for item in args.tier:
        key, _, value = item.partition("=")
        if key not in policy["models"]["tiers"]:
            print(f"error: unknown tier {key}", file=sys.stderr)
            return 2
        policy["models"]["tiers"][key]["model"] = value
        changed = True
    if changed:
        (root / al.POLICY_PATH).write_text(json.dumps(policy, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"updated {al.POLICY_PATH}")

    files = al.generated_files(policy, root)
    expected_agent_files = {p for p in files if p.startswith(al.AGENTS_DIR.as_posix() + "/")}
    for rel, content in files.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        if not path.exists() or path.read_text(encoding="utf-8") != content:
            path.write_text(content, encoding="utf-8")
            print(f"wrote {rel}")
    # remove agent files of agents no longer in the policy
    agents_dir = root / al.AGENTS_DIR
    for f in sorted(agents_dir.glob("*.md")):
        if f.relative_to(root).as_posix() not in expected_agent_files:
            f.unlink()
            print(f"removed stale {f.relative_to(root).as_posix()}")
    print(f"{len(policy['agents'])} agents, {len(files)} generated files up to date")
    return 0


if __name__ == "__main__":
    sys.exit(main())

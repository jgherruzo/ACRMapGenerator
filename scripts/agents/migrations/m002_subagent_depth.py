#!/usr/bin/env python3
"""Migration 002: allow director -> lead -> specialist delegation.

OpenCode refuses a Task when the calling session is already nested `subagent_depth`
levels deep (default 1), so leads could not reach their specialists. Sets
runtime.subagent_depth = 2 in the policy (in place), records the lesson as KNOWN-007,
and appends one decision to the ledger. Idempotent.

  python3 scripts/agents/migrations/m002_subagent_depth.py [--dry-run]
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
MIGRATION_ID = "m002-subagent-depth"


def rw(path: Path, fn, dry: bool, changes: list):
    data = json.loads(path.read_text(encoding="utf-8"))
    before = json.dumps(data, sort_keys=True)
    fn(data)
    if json.dumps(data, sort_keys=True) != before:
        changes.append(f"update {path.relative_to(ROOT)}")
        if not dry:
            path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def policy(p):
    p["runtime"]["subagent_depth"] = max(2, p["runtime"].get("subagent_depth", 1))
    p.setdefault("migrations", [])
    if MIGRATION_ID not in p["migrations"]:
        p["migrations"].append(MIGRATION_ID)


def known(k):
    if not any(x["id"] == "KNOWN-007" for x in k["known"]):
        k["known"].append({
            "id": "KNOWN-007",
            "what": "oc_live_test.py cannot execute Task probes (they would call a model). Delegation is checked from the resolved rules and from subagent_depth in `opencode debug config`, not by a real nested Task.",
            "accepted_because": "A permission allow is not the whole runtime: subagent_depth (default 1) blocked leads from reaching specialists although every task rule was correct. The static and config checks now cover that limit.",
            "watch": "After any OpenCode upgrade, run one real /execute row through a lead and confirm check_subagents.py shows a grandchild session.",
            "probes": []})


def ledger(led):
    if any(d.get("migration") == MIGRATION_ID for d in led["decisions"]):
        return
    nxt = max(int(d["id"].split("-")[1]) for d in led["decisions"]) + 1
    led["decisions"].append({
        "id": f"D-{nxt:04d}", "date": dt.date.today().isoformat(), "sprint": 0,
        "decision": "OpenCode subagent_depth is 2 so leads can delegate to their specialists; specialists still cannot delegate (task deny).",
        "source": "OpenCode 1.19.6 error 'Subagent depth limit reached (1)' when preprocess-lead called laz-specialist (Phase 1 part B).",
        "check": "E_TASK_GRAPH", "status": "active", "migration": MIGRATION_ID})


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)
    changes: list = []
    rw(ROOT / "agents/policy/agent_policy.json", policy, args.dry_run, changes)
    rw(ROOT / "agents/policy/known-issues.json", known, args.dry_run, changes)
    rw(ROOT / "docs/pnoa/decisions-ledger.yaml", ledger, args.dry_run, changes)
    for c in changes:
        print(("would " if args.dry_run else "") + c)
    print(f"{MIGRATION_ID}: {len(changes)} change(s)" + (" (dry run)" if args.dry_run else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())

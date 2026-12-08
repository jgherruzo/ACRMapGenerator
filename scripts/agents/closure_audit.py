#!/usr/bin/env python3
"""Blocking closure audit (practice 11, lessons P7 and P10).

  python3 scripts/agents/closure_audit.py --sprint-branch pnoa/sprint-1 [--report docs/pnoa/closure/x.md]

FAILS when:
  - check_policy.py (static) reports any error
  - an active ledger decision points to a check that does not exist
  - a ledger decision is still pending_check and the sprint report relies on it
  - the closure report cites a D-id that is not in the ledger
  - a commit listed in sprint-current.md as delivered is not on the sprint branch
  - a sprint row is still todo/doing/review/blocked
  - the closure report relies on a superseded decision
  - a generated view (pack, binding decisions) is stale
WARNS on pending checks not relied upon. Reports only; never fixes anything.
After PASS the director archives the finished rows to docs/pnoa/sprints/.
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import agentlib as al  # noqa: E402
import check_policy  # noqa: E402

SPRINT = Path("docs/pnoa/sprint-current.md")


def git(root, *args):
    return subprocess.run(["git", *args], cwd=root, capture_output=True, text=True)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", type=Path, default=al.ROOT)
    ap.add_argument("--sprint-branch", required=True)
    ap.add_argument("--report", type=Path, help="closure report to cross-check (cited D-ids)")
    args = ap.parse_args(argv)
    root = args.root.resolve()
    fails, warns = [], []

    rep = check_policy.run_checks(root, runtime=False)
    fails += [f"{c}: {m}" for c, m in rep.errors]

    ledger = check_policy.load_ledger(root)
    eff = al.effective_ledger(ledger)
    report_text = (root / args.report).read_text(encoding="utf-8") if args.report else ""
    cited = set(re.findall(r"\bD-\d{4}\b", report_text))
    for did in sorted(cited - set(eff)):
        fails.append(f"closure report cites {did}, which is not in the ledger")
    for did in sorted(cited):
        if did in eff and eff[did]["status"] == "superseded":
            fails.append(f"closure report relies on {did}, superseded by {eff[did]['superseded_by']}")
    for did, e in eff.items():
        if e["status"] == "pending_check":
            (fails if did in cited else warns).append(
                f"{did} still has no check (pending: {e['entry'].get('pending_task', '?')})"
                + (" and the closure report relies on it" if did in cited else ""))

    import build_views
    for rel, why in build_views.stale_views(al.load_policy(root), root):
        fails.append(f"view {rel} is STALE ({why}): run build_views.py before closing")

    sprint_text = (root / SPRINT).read_text(encoding="utf-8") if (root / SPRINT).exists() else ""
    rows = [ln for ln in sprint_text.splitlines() if re.match(r"^\|\s*T-\d", ln)]
    for ln in rows:
        cells = [c.strip() for c in ln.strip("|").split("|")]
        status = cells[-1].lower() if cells else ""
        if status not in ("done", "dropped"):
            fails.append(f"sprint row not closed: {cells[0]} status={status}")

    if git(root, "rev-parse", "--verify", args.sprint_branch).returncode != 0:
        fails.append(f"sprint branch {args.sprint_branch} does not exist")
    else:
        for sha in sorted(set(re.findall(r"\bcommit[:= ]+([0-9a-f]{7,40})\b", sprint_text))):
            r = git(root, "branch", "--contains", sha, "--format=%(refname:short)")
            branches = r.stdout.split()
            if r.returncode != 0 or args.sprint_branch not in branches:
                fails.append(f"commit {sha} is not on {args.sprint_branch} (on: {', '.join(branches) or 'none'})")

    for w in warns:
        print(f"WARN {w}")
    for f in fails:
        print(f"FAIL {f}")
    print("CLOSURE AUDIT:", "FAIL" if fails else "PASS", f"({len(fails)} failures, {len(warns)} warnings)")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())

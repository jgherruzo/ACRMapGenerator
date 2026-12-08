#!/usr/bin/env python3
"""Migration 001: "keep the source of truth whole, give agents small generated views".

Safe on a team that is already working:
  - edits agents/policy/agent_policy.json in place (keeps your DATA_ROOT, versions and tiers),
  - APPENDS decisions to the ledger (never edits an existing entry),
  - inserts rules into AGENTS.md and two prompts only if they are not there yet,
  - creates new files only when they do not exist,
  - never touches sprint-current.md, the spec or any agent-written report.
Idempotent: running it twice changes nothing the second time.

  python3 scripts/agents/migrations/m001_read_path.py            # apply
  python3 scripts/agents/migrations/m001_read_path.py --dry-run  # show what would change
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
MIGRATION_ID = "m001-read-path"

# Windows observed with `opencode models opencode --verbose` on 1.19.6 (2026-12-08).
WINDOWS = {
    "opencode/big-pickle": (200000, 32000),
    "opencode/iceman-free": (262144, 131072),
    "opencode/nemotron-3.5-super-vl-free": (1048576, 131072),
    "opencode/deepseek-v4.1-flash-free": (200000, 32000),
    "opencode/mimo-v2.6-flash-free": (200000, 32000),
    "opencode/nemotron-3.5-lightning-free": (262144, 262144),
    "opencode/glm-5.3-flash-free": (200000, 32000),
    "opencode/hy4-flash-free": (1048576, 65536),
    "opencode/flint-40b-free": (262144, 65536),
}

VIEW_READERS = ["pnoa-director", "spec-keeper", "preprocess-lead", "integration-lead", "qa-lead",
                "code-reviewer", "geodesy-specialist"]

ARTIFACTS = [
    {"path": "${DOCS}/SPEC.md", "writer": "human (sealed)", "readers": ["all agents"],
     "via": "their pack (docs/pnoa/packs/<agent>.md); fallback: the named sections"},
    {"path": "${DOCS}/decisions-ledger.yaml", "writer": "spec-keeper (append-only)",
     "readers": ["spec-keeper (whole)", "leads, director, reviewer, geodesy"],
     "via": "docs/pnoa/views/binding-decisions.md; specialists get decisions scoped to them in their pack"},
    {"path": "${DOCS}/sprint-current.md", "writer": "pnoa-director", "readers": ["all agents"],
     "via": "grep of their own T-id row; history moves to docs/pnoa/sprints/ at close"},
    {"path": "${DOCS}/implementation-map.md", "writer": "spec-keeper", "readers": ["leads", "provider-specialist"],
     "via": "grep of the spec item or file they work on"},
    {"path": "${DOCS}/verify-checklist.md", "writer": "spec-keeper", "readers": ["qa-lead"], "via": "whole (short)"},
    {"path": "${DOCS}/policy-proposals.md", "writer": "spec-keeper", "readers": ["human"], "via": "whole"},
    {"path": "${DOCS}/spec-changelog.md", "writer": "spec-keeper", "readers": ["human"],
     "via": "whole; agents never need it"},
    {"path": "${DOCS}/data-acquisition.md", "writer": "lidar-data-specialist", "readers": ["human"], "via": "whole"},
]

DECISIONS = [
    ("The sealed spec and the ledger stay whole; agents read generated views (packs, binding-decisions) that carry the sha256 of their sources. spec-keeper rebuilds them with build_views.py after every ledger append.",
     "Lesson 'keep the source of truth whole, give agents small generated views', points 1 and 8.", "W_VIEW_STALE, E_PACK", None),
    ("A view is never normative: if it disagrees with its source the source wins and the agent says so; a missing or STALE view means reading the source section directly and saying so.",
     "Same lesson, point 2.", "W_VIEW_STALE", None),
    ("Reading budgets are measured in estimated tokens against each model's window; mandatory reading over 40% raises an alert. KB is informational. Size never blocks a sprint.",
     "Same lesson, point 3.", "W_BUDGET", ["D-0010"]),
    ("The ledger is append-only: registered entries are never edited; corrections are new entries with `supersedes`, a missing check is added with `completes`. Agents read only binding entries.",
     "Same lesson, point 5.", "E_LEDGER_EDIT", None),
    ("Live documents carry no revision history; spec-keeper writes history as one line per change in docs/pnoa/spec-changelog.md.",
     "Same lesson, point 4.", "W_HISTORY_TEXT", None),
    ("Editorial shrinking of sealed or append-only files is not allowed until a verified reseal script exists (identical counts, verified diff, human approval).",
     "Same lesson, point 6. No such script yet: the hash and append-only checks block hand-trimming.", "E_SPEC_HASH, E_LEDGER_EDIT", None),
    ("sprint-current.md holds the current plan only; finished rows move to docs/pnoa/sprints/ at sprint close (/close-sprint); lines stay under 1,500 characters.",
     "Same lesson, point 7.", "W_SPRINT_SIZE, W_LINE_LENGTH", None),
    ("Every owned artifact declares its read path (writer, readers, view) in the policy before agents start writing it.",
     "Same lesson, design rule.", "W_NO_READ_PATH", None),
]

AGENTS_RULES = """- R11 Read path: the spec and the ledger stay whole; you read your pack and the views named in your file. Views are generated and not normative: if one disagrees with its source, the source wins and you say so; if one is missing or STALE, read the source section directly and say that you did.
- R12 Append-only ledger: nobody edits a registered decision. A correction is a new entry that `supersedes` the old one.
- R13 No history in live documents: no "rev N", "round N", "was..." or "amended in...". History goes to `docs/pnoa/spec-changelog.md` (spec-keeper).
"""

SPEC_KEEPER_ADD = """
## Read path duties

- The ledger is append-only. Never edit or delete an entry. To correct one, append a new entry with `"supersedes": ["D-xxxx"]`; to give a pending decision its check, append an entry with `"completes": "D-xxxx"` and the `check`.
- Give decisions that concern specific agents a `"scope": ["agent-name", ...]` so they appear in those agents' packs.
- After every append, run `python3 scripts/agents/build_views.py` so packs and `docs/pnoa/views/binding-decisions.md` match the ledger.
- Live documents (implementation map, verify checklist) state things as they are now. Each change you make also adds one line to `docs/pnoa/spec-changelog.md`: date, file, what changed, why.
- Keep every line under 1,500 characters; read tools truncate longer lines.
"""

DIRECTOR_ADD = """
## Keeping the sprint file small

- `docs/pnoa/sprint-current.md` holds the current plan only. At `/close-sprint`, move finished rows to `docs/pnoa/sprints/sprint-<n>.md` and keep only open rows and the Blocked table.
- After each phase gate run `python3 scripts/agents/build_views.py --check`; if anything is STALE, run it without `--check`.
- When you hand a task over, give the T-id. The agent greps its row; never paste the sprint file.
"""

CLOSE_SPRINT_CMD = """---
description: Archive the closed sprint and keep sprint-current.md to the current plan
agent: pnoa-director
---
Only after /closure-audit reported PASS for sprint $ARGUMENTS:

1. Move every row with status done or dropped from docs/pnoa/sprint-current.md to docs/pnoa/sprints/sprint-$ARGUMENTS.md (create it), keeping the table header.
2. Leave in sprint-current.md only open rows, the Blocked table and the next sprint branch name.
3. Run `python3 scripts/agents/build_views.py`, then `python3 scripts/agents/check_policy.py` and report any warning.
4. Commit: `git add docs/pnoa && git commit -m "Close sprint $ARGUMENTS"`.
"""


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def dump(path: Path, data, dry: bool, changes: list):
    text = json.dumps(data, indent=2, ensure_ascii=False) + "\n"
    # compare content, not formatting: a missing final newline is not a change
    if json.loads(path.read_text(encoding="utf-8")) != data:
        changes.append(f"update {path.relative_to(ROOT)}")
        if not dry:
            path.write_text(text, encoding="utf-8")


def add_unique(lst: list, items):
    for it in items:
        if it not in lst:
            lst.append(it)


def migrate_policy(dry, changes):
    path = ROOT / "agents/policy/agent_policy.json"
    p = load(path)
    rb = p["reading_budget"]
    rb.update({"max_window_fraction": rb.get("max_window_fraction", 0.4),
               "chars_per_token": rb.get("chars_per_token", 4),
               "line_max_chars": rb.get("line_max_chars", 1500),
               "sprint_current_max_tokens": rb.get("sprint_current_max_tokens", 8000)})
    rb["rule"] = ("Read your pack, the views named in your file, your own task row (grep its T-id in "
                  "docs/pnoa/sprint-current.md) and the files you will change. Never read whole tracking files, "
                  "the whole spec, the whole ledger or the whole repo.")
    rb["note"] = "Budgets are estimated tokens against the model window and only raise alerts; pack_max_kb is informational."
    for t in p["models"]["tiers"].values():
        if t["model"] in WINDOWS and "context_tokens" not in t:
            t["context_tokens"], t["output_tokens"] = WINDOWS[t["model"]]
    p["runners"].setdefault("build_views", ["python3 scripts/agents/build_views.py*"])
    add_unique(p["common_permissions"]["edit_always_deny"], ["${DOCS}/views/**"])
    a = p["agents"]
    add_unique(a["spec-keeper"]["owns"], ["${DOCS}/spec-changelog.md"])
    add_unique(a["pnoa-director"]["owns"], ["${DOCS}/sprints/**"])
    for n in ("spec-keeper", "pnoa-director"):
        add_unique(a[n]["runners"], ["build_views"])
    for n in VIEW_READERS:
        a[n].setdefault("views", [])
        add_unique(a[n]["views"], ["binding-decisions"])
    p.setdefault("history_free", ["${DOCS}/implementation-map.md", "${DOCS}/verify-checklist.md"])
    have = {x["path"] for x in p.get("artifacts", [])}
    p.setdefault("artifacts", [])
    p["artifacts"] += [x for x in ARTIFACTS if x["path"] not in have]
    p.setdefault("migrations", [])
    add_unique(p["migrations"], [MIGRATION_ID])
    dump(path, p, dry, changes)


def migrate_ledger(dry, changes):
    path = ROOT / "docs/pnoa/decisions-ledger.yaml"
    led = load(path)
    if any(d.get("migration") == MIGRATION_ID for d in led["decisions"]):
        return
    nums = [int(d["id"].split("-")[1]) for d in led["decisions"]]
    nxt = max(nums) + 1
    today = dt.date.today().isoformat()
    for text, source, check, supersedes in DECISIONS:
        entry = {"id": f"D-{nxt:04d}", "date": today, "sprint": 0, "decision": text, "source": source,
                 "check": check, "status": "active", "migration": MIGRATION_ID}
        if supersedes:
            entry["supersedes"] = supersedes
        led["decisions"].append(entry)
        nxt += 1
    dump(path, led, dry, changes)


def migrate_known(dry, changes):
    path = ROOT / "agents/policy/known-issues.json"
    k = load(path)
    if not any(x["id"] == "KNOWN-006" for x in k["known"]):
        k["known"].append({
            "id": "KNOWN-006",
            "what": "Token budgets are estimates (characters / 4), not the models' real tokenizers.",
            "accepted_because": "They only raise alerts; the share of the window is what matters, not the exact count.",
            "watch": "If a model fails with context errors below the alert level, lower chars_per_token in the policy.",
            "probes": []})
        dump(path, k, dry, changes)


def insert_once(path: Path, marker: str, text: str, after: str | None, dry, changes):
    content = path.read_text(encoding="utf-8")
    if marker in content:
        return
    if after and after in content:
        i = content.index(after) + len(after)
        content = content[:i] + text + content[i:]
    else:
        content = content.rstrip("\n") + "\n" + text
    changes.append(f"update {path.relative_to(ROOT)}")
    if not dry:
        path.write_text(content, encoding="utf-8")


def create_once(path: Path, text: str, dry, changes):
    if path.exists():
        return
    changes.append(f"create {path.relative_to(ROOT)}")
    if not dry:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)
    dry, changes = args.dry_run, []
    migrate_policy(dry, changes)
    migrate_ledger(dry, changes)
    migrate_known(dry, changes)
    agents_md = ROOT / "AGENTS.md"
    r10 = next((ln for ln in agents_md.read_text(encoding="utf-8").splitlines() if ln.startswith("- R10 ")), None)
    insert_once(agents_md, "- R11 Read path", AGENTS_RULES, (r10 + "\n") if r10 else None, dry, changes)
    insert_once(ROOT / "agents/prompts/spec-keeper.md", "## Read path duties", SPEC_KEEPER_ADD, None, dry, changes)
    insert_once(ROOT / "agents/prompts/pnoa-director.md", "## Keeping the sprint file small", DIRECTOR_ADD, None, dry, changes)
    create_once(ROOT / ".opencode/commands/close-sprint.md", CLOSE_SPRINT_CMD, dry, changes)
    create_once(ROOT / "docs/pnoa/spec-changelog.md",
                "# Spec changelog\n\nWriter: spec-keeper. One line per change to a live document: date | file | what | why.\n"
                "Agents never need to read this file.\n\n", dry, changes)
    create_once(ROOT / "docs/pnoa/sprints/.gitkeep", "", dry, changes)
    for c in changes:
        print(("would " if dry else "") + c)
    print(f"{MIGRATION_ID}: {len(changes)} change(s)" + (" (dry run)" if dry else ""))
    if not dry and changes:
        print("next: python3 scripts/agents/gen_agents.py && python3 scripts/agents/check_policy.py --budgets")
    return 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""Detect subagent failures that do not show in the result text (lesson P5).

  python3 scripts/agents/check_subagents.py --last           # children of the latest root session
  python3 scripts/agents/check_subagents.py --session ses_x  # children of one session
  python3 scripts/agents/check_subagents.py --selftest       # verify the store layout (after upgrades)

Reads OpenCode's SQLite store read-only (KNOWN-001). For every child session it
looks at the last assistant message and flags:
  TRUNCATED  finish reason 'length' (output cap hit; the caller got nothing useful)
  ERROR      the message carries an error
  EMPTY      no text and no tool output in the final message
  RUNNING    not completed yet
It also reports the peak number of child sessions active at the same time
(the 3-active-agent rule, KNOWN-003). Exit 1 if any child failed.
"""
from __future__ import annotations

import argparse
import json
import os
import sqlite3
import sys
from pathlib import Path


def default_db() -> Path:
    base = os.environ.get("XDG_DATA_HOME") or str(Path.home() / ".local/share")
    return Path(base) / "opencode" / "opencode.db"


def connect(db: Path) -> sqlite3.Connection:
    if not db.exists():
        raise SystemExit(f"error: OpenCode store not found at {db}")
    return sqlite3.connect(f"file:{db}?mode=ro", uri=True)


def columns(con, table) -> set:
    return {r[1] for r in con.execute(f"PRAGMA table_info({table})")}


def selftest(con) -> int:
    need = {"session": {"id", "parent_id", "title", "directory"},
            "message": {"id", "session_id", "data", "time_created"},
            "part": {"id", "message_id", "session_id", "data"}}
    ok = True
    for table, cols in need.items():
        missing = cols - columns(con, table)
        if missing:
            ok = False
            print(f"FAIL table {table}: missing columns {sorted(missing)}")
    finishes = {}
    for (data,) in con.execute("select data from message order by time_created desc limit 500"):
        info = json.loads(data)
        if info.get("role") == "assistant":
            key = info.get("finish", "<no finish field>") if not info.get("error") else "<error>"
            finishes[key] = finishes.get(key, 0) + 1
    print("assistant finish values seen (last 500 messages):", finishes or "none yet")
    if finishes and set(finishes) <= {"<no finish field>", "<error>"}:
        print("WARN no 'finish' field seen: TRUNCATED detection cannot work on this version (update KNOWN-001)")
    print("selftest", "OK" if ok else "FAILED")
    return 0 if ok else 1


def classify(con, session_id: str) -> tuple[str, str]:
    rows = con.execute("select id, data from message where session_id=? order by time_created", (session_id,)).fetchall()
    assistants = [(mid, json.loads(d)) for mid, d in rows if json.loads(d).get("role") == "assistant"]
    if not assistants:
        return "EMPTY", "no assistant message"
    mid, info = assistants[-1]
    if info.get("error"):
        err = info["error"]
        return "ERROR", (err.get("data", {}) or {}).get("message", err.get("name", "error"))[:160]
    if info.get("finish") == "length":
        return "TRUNCATED", "output cap reached (finish=length)"
    if not info.get("time", {}).get("completed"):
        return "RUNNING", "not completed"
    parts = [json.loads(d) for (d,) in con.execute("select data from part where message_id=?", (mid,))]
    text = "".join(p.get("text", "") for p in parts if p.get("type") == "text").strip()
    tools = [p for p in parts if p.get("type") == "tool"]
    if not text and not tools:
        return "EMPTY", "final message has no text and no tool calls"
    return "OK", f"finish={info.get('finish', '?')}"


def peak_parallel(con, child_ids) -> int:
    events = []
    for cid in child_ids:
        times = [json.loads(d).get("time", {}) for (d,) in con.execute("select data from message where session_id=?", (cid,))]
        starts = [t["created"] for t in times if t.get("created")]
        ends = [t.get("completed") or t.get("created") for t in times if t.get("created")]
        if starts:
            events += [(min(starts), 1), (max(ends), -1)]
    cur = peak = 0
    for _, delta in sorted(events, key=lambda e: (e[0], e[1])):
        cur += delta
        peak = max(peak, cur)
    return peak


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db", type=Path, default=default_db())
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--last", action="store_true")
    g.add_argument("--session")
    g.add_argument("--selftest", action="store_true")
    ap.add_argument("--max-parallel", type=int, default=2, help="expected cap of parallel children (lead: 2)")
    args = ap.parse_args(argv)
    con = connect(args.db)
    if args.selftest:
        return selftest(con)

    if args.last:
        here = str(Path.cwd().resolve())
        row = con.execute("select id from session where parent_id is null and directory=? "
                          "order by time_updated desc limit 1", (here,)).fetchone() \
            or con.execute("select id from session where parent_id is null order by time_updated desc limit 1").fetchone()
        if not row:
            print("no sessions found")
            return 0
        root_id = row[0]
    else:
        root_id = args.session

    # walk the whole subtree (director -> lead -> specialist)
    children, frontier = [], [root_id]
    while frontier:
        cur = frontier.pop()
        for (cid, title) in con.execute("select id, title from session where parent_id=? order by time_created", (cur,)):
            children.append((cid, title, cur))
            frontier.append(cid)
    if not children:
        print(f"{root_id}: no subagent sessions")
        return 0
    failed = 0
    for cid, title, parent in children:
        status, detail = classify(con, cid)
        failed += status not in ("OK", "RUNNING")
        print(f"{status:9} {cid}  {title[:60]!r}  ({detail})")
    direct = [c for c, _, p in children if p == root_id]
    peak = peak_parallel(con, direct)
    print(f"peak parallel children of {root_id}: {peak}" + ("  WARN over cap" if peak > args.max_parallel else ""))
    if failed:
        print(f"{failed} failed subagent(s): requeue with a smaller pack, then escalate, then stop and ask.")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())

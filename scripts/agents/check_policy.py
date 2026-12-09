#!/usr/bin/env python3
"""Check that policy, generated files, prose and (optionally) the OpenCode runtime agree.

  python3 scripts/agents/check_policy.py             # static checks + drift
  python3 scripts/agents/check_policy.py --runtime   # + what OpenCode actually resolves

Exit 0 when there are no errors, 1 otherwise. Every finding has an E_* code
that a ledger entry or a test refers to (lesson P10).
"""
from __future__ import annotations

import argparse
import fnmatch
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import agentlib as al  # noqa: E402

CODES = {
    "E_POLICY_DRIFT": "a generated file differs from what the policy generates",
    "E_ORDER": "a rule list does not start with a catch-all deny",
    "E_ASK": "an 'ask' effect exists somewhere (it would make the human present)",
    "E_OWNER_CONFLICT": "two agents own overlapping paths without a declared exception",
    "E_HUMAN_ONLY": "an agent can edit a human-only path",
    "E_TASK_GRAPH": "delegation graph broken (unknown agent, specialist delegating, unreachable agent, escalation not lead-only)",
    "E_MODEL_NOT_FREE": "a tier model is not an OpenCode free model id",
    "E_MODEL_UNAVAILABLE": "a tier model is not listed by `opencode models opencode`",
    "E_DEFAULT_AGENT": "default agent missing, not primary, or not what OpenCode resolves",
    "E_BUILTIN": "a built-in agent (build/plan/general/explore) is still enabled",
    "E_RUNNER_BYPASS": "an agent can run tests or installs outside the runners, or a non-QA agent can run the full suite",
    "E_GIT_TREE": "an agent can run a branch-changing git command, or a non-director can commit",
    "E_CONCURRENCY": "generated prompts do not carry the policy's concurrency numbers",
    "E_PACK": "a pack is missing or over the reading budget",
    "E_SPEC_HASH": "docs/pnoa/SPEC.md changed after it was sealed",
    "E_LEDGER": "ledger unparseable, or an active entry has no known check",
    "E_COMMANDS": "a slash command routes to an unknown agent",
    "E_RUNTIME_DRIFT": "OpenCode resolves different permission rules than the generated config",
    "E_LEDGER_EDIT": "a registered ledger entry was edited or removed (corrections must be new entries)",
    # Warnings: size and freshness are alerts, never blockers (lesson: never block a sprint on size)
    "W_VIEW_STALE": "a generated view (pack or decisions view) no longer matches its sources",
    "W_BUDGET": "an agent's mandatory reading exceeds the share of its model window set in the policy",
    "W_LINE_LENGTH": "a line agents read is longer than the read tools handle",
    "W_SPRINT_SIZE": "sprint-current.md holds more than the current plan should",
    "W_HISTORY_TEXT": "a live document carries revision history",
    "W_NO_READ_PATH": "an owned artifact has no declared read path",
    "W_PENDING_CHECK": "a decision still has no check",
    "W_PRIMARY": "a non-default agent is primary",
}

PROBE_EDITS = ["agents/policy/agent_policy.json", "opencode.jsonc", ".opencode/agents/x.md",
               "AGENTS.md", "scripts/agents/run_tests.sh", "docs/pnoa/SPEC.md"]
BRANCH_CMDS = ["git checkout main", "git checkout -- x", "git switch main", "git stash", "git reset --hard",
               "git restore x", "git clean -fd", "git rebase main", "git merge main", "git worktree add ../w",
               "git branch new", "git push"]
BYPASS_CMDS = ["pytest", "pytest tests", "python -m pytest", "python3 -m pytest -q", "uv run pytest",
               "pip install x", "uv add x", "uv sync", "conda install x", "powershell.exe -c x", "pwsh -c x"]


class Report:
    def __init__(self):
        self.errors: list[tuple[str, str]] = []
        self.warnings: list[str] = []

    def err(self, code: str, msg: str):
        assert code in CODES, code
        self.errors.append((code, msg))

    def warn(self, code: str, msg: str = ""):
        if not msg:  # legacy call style warn(msg)
            code, msg = "W_PENDING_CHECK", code
        assert code in CODES, code
        self.warnings.append(f"{code}: {msg}")


# --------------------------------------------------------------------------- static checks

def check_drift(policy, root, rep):
    for rel, expected in al.config_files(policy, root).items():
        path = root / rel
        if not path.exists():
            rep.err("E_POLICY_DRIFT", f"{rel} missing (run gen_agents.py)")
        elif path.read_text(encoding="utf-8") != expected:
            rep.err("E_POLICY_DRIFT", f"{rel} differs from the policy (run gen_agents.py)")
    agents_dir = root / al.AGENTS_DIR
    if agents_dir.exists():
        for f in agents_dir.glob("*.md"):
            if f.stem not in policy["agents"]:
                rep.err("E_POLICY_DRIFT", f"{f.relative_to(root).as_posix()} is not in the policy")
    import build_views
    for rel, why in build_views.stale_views(policy, root):
        if why == "missing" and rel.startswith(al.PACKS_DIR.as_posix()):
            rep.err("E_PACK", f"{rel} missing (run build_views.py)")
        else:
            rep.warn("W_VIEW_STALE", f"STALE {rel}: {why} (run build_views.py)")


def iter_rule_lists(perm):
    for key, val in perm.items():
        if isinstance(val, dict):
            yield key, val


def check_order_and_ask(cfg, rep):
    def walk(obj, where):
        if isinstance(obj, dict):
            for k, v in obj.items():
                walk(v, f"{where}.{k}")
        elif obj == "ask":
            rep.err("E_ASK", f"'ask' at {where}")
    walk(cfg, "config")
    if list(cfg.get("permission", {}).items())[:1] != [("*", "deny")]:
        rep.err("E_ORDER", "global permission must start with '*': 'deny'")
    for name, agent in cfg.get("agent", {}).items():
        perm = agent.get("permission")
        if perm is None:
            continue
        if list(perm.items())[:1] != [("*", "deny")]:
            rep.err("E_ORDER", f"{name}: permission must start with '*': 'deny'")
        for key, rules in iter_rule_lists(perm):
            if key == "read":
                continue  # read starts with allow by design; *.env denies come after
            if list(rules.items())[:1] != [("*", "deny")]:
                rep.err("E_ORDER", f"{name}.{key}: first rule must be '*': 'deny'")


def _concrete(pattern: str) -> str:
    return pattern.replace("**", "x").replace("*", "x")


def overlaps(a: str, b: str) -> bool:
    if a == b:
        return True
    return fnmatch.fnmatchcase(_concrete(a), b.replace("**", "*")) or \
        fnmatch.fnmatchcase(_concrete(b), a.replace("**", "*"))


def check_ownership(policy, rep):
    p = al.expanded_policy(policy)
    owners = [(n, pat) for n, a in p["agents"].items() for pat in a.get("owns", [])]
    for i, (n1, p1) in enumerate(owners):
        for n2, p2 in owners[i + 1:]:
            if n1 != n2 and overlaps(p1, p2):
                rep.err("E_OWNER_CONFLICT", f"{n1} owns {p1} and {n2} owns {p2}")
    for n, a in p["agents"].items():
        if a.get("free_scope") and not a.get("free_role"):
            rep.err("E_OWNER_CONFLICT", f"{n} has free_scope but is not a declared free_role agent")


def check_human_only(policy, cfg, rep):
    probes = PROBE_EDITS + [policy["variables"]["DATA_ROOT"] + "/raw/laz/x.laz"]
    for name in policy["agents"]:
        edit = cfg["agent"][name]["permission"]["edit"]
        for path in probes:
            if al.last_match(edit, path) != "deny":
                rep.err("E_HUMAN_ONLY", f"{name} could edit {path}")


def check_task_graph(policy, rep):
    agents = policy["agents"]
    default = policy["runtime"]["default_agent"]
    reached = {default}
    frontier = [default]
    while frontier:
        cur = frontier.pop()
        for t in agents[cur].get("task", []):
            if t not in agents:
                rep.err("E_TASK_GRAPH", f"{cur} delegates to unknown agent {t}")
                continue
            if t not in reached:
                reached.add(t)
                frontier.append(t)
    for n, a in agents.items():
        if n not in reached:
            rep.err("E_TASK_GRAPH", f"{n} is unreachable from {default}")
        if a["level"] == 3 and a.get("task"):
            rep.err("E_TASK_GRAPH", f"level-3 agent {n} must not delegate")
        if n == default and a["mode"] != "primary":
            rep.err("E_DEFAULT_AGENT", f"default agent {n} is not primary")
        if n != default and a["mode"] == "primary":
            rep.warn("W_PRIMARY", f"{n} is primary; only the default agent is expected to be primary")
    for n, a in agents.items():
        if "developer-escalation" in a.get("task", []) and not n.endswith("-lead"):
            rep.err("E_TASK_GRAPH", f"{n} may call developer-escalation but is not a lead")
    if default not in agents:
        rep.err("E_DEFAULT_AGENT", f"default agent {default} not in policy")
    # OpenCode refuses a Task when the caller's nesting level >= subagent_depth (default 1).
    depth = policy["runtime"].get("subagent_depth", 1)
    for n, a in agents.items():
        if a.get("task") and a["level"] > depth:
            rep.err("E_TASK_GRAPH", f"{n} (level {a['level']}) delegates, but subagent_depth={depth} "
                                    f"blocks Tasks from nesting level {a['level'] - 1}; set runtime.subagent_depth >= {a['level']}")


def check_models(policy, rep):
    pats = policy["models"]["free_id_patterns"]
    for tier, t in policy["models"]["tiers"].items():
        for key in ("model", "fallback"):
            mid = t[key]
            if not any(fnmatch.fnmatchcase(mid, p) for p in pats):
                rep.err("E_MODEL_NOT_FREE", f"tier {tier} {key} {mid} is not a free model id")


def check_builtins(policy, cfg, rep):
    for b in ("build", "plan", "general", "explore"):
        if not cfg["agent"].get(b, {}).get("disable"):
            rep.err("E_BUILTIN", f"built-in agent {b} is not disabled")
    if cfg.get("default_agent") != policy["runtime"]["default_agent"]:
        rep.err("E_DEFAULT_AGENT", "opencode.jsonc default_agent differs from the policy")


def check_runner_bypass(policy, cfg, rep):
    for name in policy["agents"]:
        bash = cfg["agent"][name]["permission"]["bash"]
        for cmd in BYPASS_CMDS:
            if al.last_match(bash, cmd) != "deny":
                rep.err("E_RUNNER_BYPASS", f"{name} could run `{cmd}`")
        if name != "qa-lead" and al.last_match(bash, "bash scripts/agents/run_tests.sh full") != "deny":
            rep.err("E_RUNNER_BYPASS", f"{name} could run the full suite outside /verify-loop")
        for cmd in BRANCH_CMDS:
            if al.last_match(bash, cmd) != "deny":
                rep.err("E_GIT_TREE", f"{name} could run `{cmd}`")
        if name != policy["runtime"]["default_agent"] and al.last_match(bash, "git commit -m x") != "deny":
            rep.err("E_GIT_TREE", f"{name} could commit; only the director commits")


def check_concurrency(policy, root, rep):
    c = policy["concurrency"]
    if c["director_parallel_tasks"] + c["lead_parallel_tasks"] > c["max_active_agents"]:
        rep.err("E_CONCURRENCY", "director + lead parallel tasks exceed max_active_agents")
    for name, a in policy["agents"].items():
        if not a.get("task"):
            continue
        path = root / al.AGENTS_DIR / f"{name}.md"
        text = path.read_text(encoding="utf-8") if path.exists() else ""
        n = c["director_parallel_tasks"] if name == policy["runtime"]["default_agent"] else c["lead_parallel_tasks"]
        if f"at most {n}" not in text or str(c["max_active_agents"]) not in text:
            rep.err("E_CONCURRENCY", f"{name}.md does not state the concurrency limits")


def budget_table(policy, root):
    rb = policy["reading_budget"]
    rows = []
    for name, a in policy["agents"].items():
        tier = policy["models"]["tiers"][a["tier"]]
        window = tier.get("context_tokens")
        reading = al.mandatory_reading(policy, name, root)
        tokens = sum(al.est_tokens(t, rb.get("chars_per_token", 4)) for _, t in reading)
        kb = sum(len(t.encode("utf-8")) for _, t in reading) / 1024
        share = tokens / window if window else None
        rows.append((name, tier["model"], window, tokens, kb, share))
    return rows


def check_budgets(policy, root, rep):
    rb = policy["reading_budget"]
    limit = rb.get("max_window_fraction", 0.4)
    for name, model, window, tokens, kb, share in budget_table(policy, root):
        if share is not None and share > limit:
            rep.warn("W_BUDGET", f"{name}: ~{tokens} tokens of mandatory reading = {share:.0%} of {model}'s "
                                 f"{window}-token window (alert at {limit:.0%})")
    max_chars = rb.get("line_max_chars", 1500)
    read_files = {p for name in policy["agents"] for p, _ in al.mandatory_reading(policy, name, root)}
    read_files.add("docs/pnoa/sprint-current.md")
    for rel in sorted(read_files):
        f = root / rel
        if not f.exists():
            continue
        for i, line in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
            if len(line) > max_chars:
                rep.warn("W_LINE_LENGTH", f"{rel}:{i} has {len(line)} chars (> {max_chars}); read tools truncate it")
    sprint = root / "docs/pnoa/sprint-current.md"
    if sprint.exists():
        t = al.est_tokens(sprint.read_text(encoding="utf-8"), rb.get("chars_per_token", 4))
        if t > rb.get("sprint_current_max_tokens", 8000):
            rep.warn("W_SPRINT_SIZE", f"sprint-current.md ~{t} tokens: archive finished rows to docs/pnoa/sprints/")


HISTORY_RE = re.compile(r"\b(rev(ision)?\s*\d+|round\s*\d+|amended (in|on)|previously|was changed|no longer)\b", re.I)


def check_history_text(policy, root, rep):
    p = al.expanded_policy(policy)
    for rel in p.get("history_free", []):
        f = root / rel
        if not f.exists():
            continue
        for i, line in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
            if HISTORY_RE.search(line):
                rep.warn("W_HISTORY_TEXT", f"{rel}:{i}: move history to docs/pnoa/spec-changelog.md")


def check_read_paths(policy, rep):
    p = al.expanded_policy(policy)
    declared = {a["path"] for a in p.get("artifacts", [])}
    for name, a in p["agents"].items():
        for pat in a.get("owns", []):
            if pat.startswith("docs/pnoa/") and "*" not in pat and pat not in declared:
                rep.warn("W_NO_READ_PATH", f"{pat} (writer {name}) has no read path in the policy's artifacts")


def check_ledger_append_only(root, rep):
    rel = al.LEDGER_PATH.as_posix()
    r = subprocess.run(["git", "show", f"HEAD:{rel}"], cwd=root, capture_output=True, text=True)
    if r.returncode != 0:
        return  # not committed yet: nothing registered to protect
    try:
        old = {d["id"]: d for d in json.loads(r.stdout)["decisions"]}
    except Exception:  # noqa: BLE001
        return
    try:
        new = {d["id"]: d for d in json.loads((root / al.LEDGER_PATH).read_text(encoding="utf-8"))["decisions"]}
    except Exception:  # noqa: BLE001
        return  # E_LEDGER reports the parse error
    for did, entry in old.items():
        if did not in new:
            rep.err("E_LEDGER_EDIT", f"{did} was removed; supersede it with a new entry instead")
        elif new[did] != entry:
            rep.err("E_LEDGER_EDIT", f"{did} was edited; corrections are new entries with `supersedes`")


def load_ledger(root):
    return json.loads((root / al.LEDGER_PATH).read_text(encoding="utf-8"))


def check_spec_and_ledger(root, rep):
    try:
        ledger = load_ledger(root)
    except Exception as exc:  # noqa: BLE001
        rep.err("E_LEDGER", f"ledger unparseable: {exc}")
        return
    sealed = [d for d in ledger["decisions"] if "sha256" in d and "SPEC" in d["decision"]]
    actual = al.sha256_file(root / al.SPEC_PATH)
    if not sealed:
        rep.err("E_SPEC_HASH", "no sealed spec hash in the ledger")
    elif sealed[-1]["sha256"] != actual:
        rep.err("E_SPEC_HASH", f"SPEC.md sha256 {actual[:12]} != sealed {sealed[-1]['sha256'][:12]}")
    ids = set()
    for d in ledger["decisions"]:
        for key in ("id", "decision", "source", "check", "status"):
            if not d.get(key):
                rep.err("E_LEDGER", f"{d.get('id', '?')}: missing {key}")
        if d.get("id") in ids:
            rep.err("E_LEDGER", f"duplicate id {d['id']}")
        ids.add(d.get("id"))
        for ref in (d.get("supersedes") or []) + ([d["completes"]] if d.get("completes") else []):
            if ref not in ids:
                rep.err("E_LEDGER", f"{d['id']} refers to {ref}, which is not an earlier entry")
    for did, e in al.effective_ledger(ledger).items():
        if e["status"] == "active":
            for part in re.split(r",\s*", e["check"] or ""):
                ok = part in CODES or part.startswith("closure_audit:") or "::" in part
                if not ok:
                    rep.err("E_LEDGER", f"{did}: active check '{part}' is not a known check")
        elif e["status"] == "pending_check":
            rep.warn("W_PENDING_CHECK", f"{did} has no check yet (pending: {e['entry'].get('pending_task', '?')})")


def check_commands(policy, root, rep):
    for f in sorted((root / al.COMMANDS_DIR).glob("*.md")):
        m = re.search(r"^agent:\s*(\S+)", f.read_text(encoding="utf-8"), re.M)
        if not m or m.group(1) not in policy["agents"]:
            rep.err("E_COMMANDS", f"{f.name}: agent {m.group(1) if m else '(none)'} unknown")


# --------------------------------------------------------------------------- runtime checks

def opencode_bin() -> str | None:
    return shutil.which("opencode")


def run_oc(args, root, timeout=120):
    """Run OpenCode with stdout sent to a temp file, not a pipe: on some systems
    OpenCode exits before flushing and a piped stdout is cut at 64 KB."""
    import tempfile
    with tempfile.TemporaryFile(mode="w+") as out, tempfile.TemporaryFile(mode="w+") as err:
        r = subprocess.run([opencode_bin(), *args], cwd=root, stdin=subprocess.DEVNULL, stdout=out, stderr=err,
                           text=True, timeout=timeout)
        out.seek(0)
        err.seek(0)
        return subprocess.CompletedProcess(r.args, r.returncode, out.read(), err.read())


def runtime_checks(policy, cfg, root, rep):
    if not opencode_bin():
        rep.err("E_RUNTIME_DRIFT", "opencode not found on PATH; runtime checks cannot run")
        return
    out = run_oc(["models", "opencode"], root)
    listed = set(out.stdout.split())
    for tier, t in policy["models"]["tiers"].items():
        if t["model"] not in listed:
            rep.err("E_MODEL_UNAVAILABLE", f"tier {tier}: {t['model']} not listed (fallback {t['fallback']}"
                    f"{' is listed' if t['fallback'] in listed else ' is NOT listed either'})")
    conf = json.loads(run_oc(["debug", "config"], root).stdout)
    if conf.get("default_agent") != policy["runtime"]["default_agent"]:
        rep.err("E_DEFAULT_AGENT", f"OpenCode resolves default_agent={conf.get('default_agent')}")
    want = policy["runtime"].get("subagent_depth", 1)
    if conf.get("subagent_depth", 1) != want:
        rep.err("E_TASK_GRAPH", f"OpenCode resolves subagent_depth={conf.get('subagent_depth', 1)}, policy wants {want}")
    for b in policy["runtime"]["disable_builtin_agents"]:
        r = run_oc(["debug", "agent", b], root)
        if r.returncode == 0 and r.stdout.strip().startswith("{"):
            rep.err("E_BUILTIN", f"OpenCode still resolves built-in agent {b}")
    for name in policy["agents"]:
        r = run_oc(["debug", "agent", name], root)
        try:
            resolved = json.loads(r.stdout)["permission"]
        except Exception:  # noqa: BLE001
            rep.err("E_RUNTIME_DRIFT", f"{name}: OpenCode could not resolve the agent: {r.stderr.strip()[:200]}")
            continue
        expected = []
        for key, val in cfg["agent"][name]["permission"].items():
            if isinstance(val, dict):
                expected += [(key, pat, act) for pat, act in val.items()]
            else:
                expected.append((key, "*", val))
        got = [(x["permission"], x["pattern"], x["action"]) for x in resolved]
        # the agent's own rules must appear, in order, as one contiguous run
        n = len(expected)
        if not any(got[i:i + n] == [(k, al_expand_home(p), a) for k, p, a in expected] for i in range(len(got) - n + 1)):
            rep.err("E_RUNTIME_DRIFT", f"{name}: resolved rules do not contain the generated rules in order")


def al_expand_home(pattern: str) -> str:
    return str(Path.home()) + pattern[1:] if pattern.startswith("~/") else pattern


# --------------------------------------------------------------------------- main

def run_checks(root: Path, runtime: bool = False) -> Report:
    rep = Report()
    policy = al.load_policy(root)
    cfg = al.build_config(policy)
    check_drift(policy, root, rep)
    check_order_and_ask(cfg, rep)
    check_ownership(policy, rep)
    check_human_only(policy, cfg, rep)
    check_task_graph(policy, rep)
    check_models(policy, rep)
    check_builtins(policy, cfg, rep)
    check_runner_bypass(policy, cfg, rep)
    check_concurrency(policy, root, rep)
    check_budgets(policy, root, rep)
    check_history_text(policy, root, rep)
    check_read_paths(policy, rep)
    check_spec_and_ledger(root, rep)
    check_ledger_append_only(root, rep)
    check_commands(policy, root, rep)
    if runtime:
        runtime_checks(policy, cfg, root, rep)
    return rep


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", type=Path, default=al.ROOT)
    ap.add_argument("--runtime", action="store_true", help="also query the installed OpenCode")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--budgets", action="store_true", help="print each agent's estimated mandatory reading")
    args = ap.parse_args(argv)
    rep = run_checks(args.root.resolve(), args.runtime)
    if args.budgets:
        policy = al.load_policy(args.root.resolve())
        print("agent | model | window | est. tokens | KB (info) | share")
        for name, model, window, tokens, kb, share in budget_table(policy, args.root.resolve()):
            print(f"{name} | {model} | {window} | {tokens} | {kb:.1f} | {share:.1%}" if share is not None
                  else f"{name} | {model} | ? | {tokens} | {kb:.1f} | ?")
    if args.json:
        print(json.dumps({"errors": rep.errors, "warnings": rep.warnings}, indent=2))
    else:
        for code, msg in rep.errors:
            print(f"ERROR {code}: {msg}")
        for msg in rep.warnings:
            print(f"WARN  {msg}")
        print(f"{len(rep.errors)} errors, {len(rep.warnings)} warnings"
              + (" (static + runtime)" if args.runtime else " (static)"))
    return 1 if rep.errors else 0


if __name__ == "__main__":
    sys.exit(main())

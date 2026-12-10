"""Every team rule has a check, and every check has a test that fails on drift (lesson P10).

Stdlib + pytest only. Each test copies the team files to a temp dir, breaks one
rule, regenerates where needed, and asserts the matching E_* code fires.
"""
from __future__ import annotations

import json
import shutil
import sqlite3
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "scripts" / "agents"))

import agentlib as al  # noqa: E402
import check_policy  # noqa: E402
import check_subagents  # noqa: E402
import closure_audit  # noqa: E402
import gen_agents  # noqa: E402

TEAM_PATHS = ["agents", "scripts/agents", ".opencode/agents", ".opencode/commands", "docs/pnoa", "AGENTS.md", "opencode.jsonc"]


@pytest.fixture()
def team(tmp_path):
    for rel in TEAM_PATHS:
        src = REPO / rel
        dst = tmp_path / rel
        if src.is_dir():
            shutil.copytree(src, dst, ignore=shutil.ignore_patterns("__pycache__", "node_modules", "*.laz", "*.LAZ"))
        else:
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
    return tmp_path


def codes(root):
    return {c for c, _ in check_policy.run_checks(root).errors}


def warns(root):
    return {w.split(":", 1)[0] for w in check_policy.run_checks(root).warnings}


def mutate_policy(root, fn, regenerate=True):
    path = root / al.POLICY_PATH
    policy = json.loads(path.read_text())
    fn(policy)
    path.write_text(json.dumps(policy, indent=2))
    if regenerate:
        assert gen_agents.main(["--root", str(root)]) == 0


def test_clean_team_has_no_errors(team):
    assert codes(team) == set()


def test_generation_is_idempotent(team, capsys):
    gen_agents.main(["--root", str(team)])
    out = capsys.readouterr().out
    assert "wrote" not in out


def test_drift_in_generated_file(team):
    f = team / ".opencode/agents/laz-specialist.md"
    f.write_text(f.read_text() + "\nextra prose\n")
    assert "E_POLICY_DRIFT" in codes(team)


def test_stale_agent_file(team):
    (team / ".opencode/agents/ghost.md").write_text("---\nmode: subagent\n---\n")
    assert "E_POLICY_DRIFT" in codes(team)


def test_ask_and_order_detected():
    cfg = {"permission": {"edit": "ask", "*": "deny"},
           "agent": {"x": {"permission": {"*": "deny", "bash": {"git *": "allow", "*": "deny"}}}}}
    rep = check_policy.Report()
    check_policy.check_order_and_ask(cfg, rep)
    found = {c for c, _ in rep.errors}
    assert {"E_ASK", "E_ORDER"} <= found


def test_owner_conflict(team):
    mutate_policy(team, lambda p: p["agents"]["laz-specialist"]["owns"].append("${PREPROC_MOD}/dtm.py"))
    assert "E_OWNER_CONFLICT" in codes(team)


def test_free_scope_without_free_role(team):
    mutate_policy(team, lambda p: p["agents"]["laz-specialist"].update(free_scope=["${PREPROC_MOD}/**"]))
    assert "E_OWNER_CONFLICT" in codes(team)


def test_human_only_path_editable(team):
    def fn(p):
        p["common_permissions"]["edit_always_deny"].remove("AGENTS.md")
        p["agents"]["documentation-writer"]["owns"].append("AGENTS.md")
    mutate_policy(team, fn)
    assert "E_HUMAN_ONLY" in codes(team)


def test_specialist_delegating(team):
    mutate_policy(team, lambda p: p["agents"]["laz-specialist"].update(task=["raster-specialist"]))
    assert "E_TASK_GRAPH" in codes(team)


def test_unreachable_agent(team):
    def fn(p):
        for a in p["agents"].values():
            if "documentation-writer" in a.get("task", []):
                a["task"].remove("documentation-writer")
    mutate_policy(team, fn)
    assert "E_TASK_GRAPH" in codes(team)


def test_nesting_depth_must_allow_leads_to_delegate(team):
    mutate_policy(team, lambda p: p["runtime"].update(subagent_depth=1))
    assert "E_TASK_GRAPH" in codes(team)


def test_escalation_only_from_leads(team):
    mutate_policy(team, lambda p: p["agents"]["spec-keeper"].update(task=["developer-escalation"]))
    assert "E_TASK_GRAPH" in codes(team)


def test_paid_model_rejected(team):
    mutate_policy(team, lambda p: p["models"]["tiers"]["coder"].update(model="opencode/gpt-5.5"))
    assert "E_MODEL_NOT_FREE" in codes(team)


def test_full_suite_outside_qa(team):
    mutate_policy(team, lambda p: p["agents"]["laz-specialist"]["runners"].append("tests_full"))
    assert "E_RUNNER_BYPASS" in codes(team)


def test_direct_pytest_allowed(team):
    def fn(p):
        p["common_permissions"]["bash_always_deny"].remove("pytest*")
        p["common_permissions"]["bash_readonly"].append("pytest*")
    mutate_policy(team, fn)
    assert "E_RUNNER_BYPASS" in codes(team)


def test_non_director_commit(team):
    mutate_policy(team, lambda p: p["agents"]["laz-specialist"]["runners"].append("git_commit"))
    assert "E_GIT_TREE" in codes(team)


def test_branch_switch_allowed(team):
    mutate_policy(team, lambda p: p["common_permissions"]["bash_always_deny"].remove("git checkout*")
                  or p["common_permissions"]["bash_readonly"].append("git checkout*"))
    assert "E_GIT_TREE" in codes(team)


def test_builtin_left_enabled(team):
    mutate_policy(team, lambda p: p["runtime"]["disable_builtin_agents"].remove("build"))
    assert "E_BUILTIN" in codes(team)


def test_default_agent_not_primary(team):
    mutate_policy(team, lambda p: p["runtime"].update(default_agent="laz-specialist"))
    assert "E_DEFAULT_AGENT" in codes(team)


def test_concurrency_over_cap(team):
    mutate_policy(team, lambda p: p["concurrency"].update(lead_parallel_tasks=3))
    assert "E_CONCURRENCY" in codes(team)


def test_concurrency_missing_from_prompt(team):
    f = team / ".opencode/agents/qa-lead.md"
    f.write_text(f.read_text().replace("at most 2", "several"))
    assert "E_CONCURRENCY" in codes(team)


def test_budget_is_an_alert_never_an_error(team):
    mutate_policy(team, lambda p: p["reading_budget"].update(max_window_fraction=0.001))
    assert "W_BUDGET" in warns(team)
    assert codes(team) == set()  # size never blocks (lesson: never block a sprint on size)


def test_missing_pack_is_an_error(team):
    (team / "docs/pnoa/packs/laz-specialist.md").unlink()
    assert "E_PACK" in codes(team)


def append_decision(root, **extra):
    path = root / al.LEDGER_PATH
    ledger = json.loads(path.read_text())
    nxt = max(int(d["id"][2:]) for d in ledger["decisions"]) + 1
    entry = {"id": f"D-{nxt:04d}", "decision": "x", "source": "test", "check": "E_ASK", "status": "active", **extra}
    ledger["decisions"].append(entry)
    path.write_text(json.dumps(ledger, indent=2))
    return entry["id"]


def test_view_stale_after_ledger_append(team):
    append_decision(team)
    assert "W_VIEW_STALE" in warns(team)
    import build_views
    assert build_views.main(["--root", str(team)]) == 0
    assert "W_VIEW_STALE" not in warns(team)


def test_views_carry_sources_and_fallback(team):
    text = (team / "docs/pnoa/packs/raster-specialist.md").read_text()
    src = al.view_sources(text)
    assert src["docs/pnoa/SPEC.md"] == al.sha256_file(team / "docs/pnoa/SPEC.md")
    assert "not normative" in text and "directly" in text


def test_superseded_decision_leaves_binding_view(team):
    import build_views
    new = append_decision(team, supersedes=["D-0001"])
    build_views.main(["--root", str(team)])
    view = (team / "docs/pnoa/views/binding-decisions.md").read_text()
    assert "| D-0001 |" not in view and f"| {new} |" in view


def test_completes_gives_pending_decision_its_check(team):
    append_decision(team, completes="D-0012", check="tests/pnoa/test_validate.py::test_raw")
    eff = al.effective_ledger(json.loads((team / al.LEDGER_PATH).read_text()))
    assert eff["D-0012"]["status"] == "active"
    assert not any("D-0012" in w for w in check_policy.run_checks(team).warnings)


def test_scoped_decision_reaches_the_agents_pack(team):
    import build_views
    did = append_decision(team, scope=["raster-specialist"], decision="DTM at 1.0 m for tile X")
    build_views.main(["--root", str(team)])
    assert did in (team / "docs/pnoa/packs/raster-specialist.md").read_text()
    assert did not in (team / "docs/pnoa/packs/laz-specialist.md").read_text()


def test_ledger_entry_edit_detected(team):
    git(team, "init", "-q", "-b", "main")
    git(team, "add", "-A")
    git(team, "commit", "-q", "-m", "base")
    path = team / al.LEDGER_PATH
    ledger = json.loads(path.read_text())
    ledger["decisions"][0]["decision"] = "rewritten"
    path.write_text(json.dumps(ledger, indent=2))
    assert "E_LEDGER_EDIT" in codes(team)


def test_ledger_append_is_fine(team):
    git(team, "init", "-q", "-b", "main")
    git(team, "add", "-A")
    git(team, "commit", "-q", "-m", "base")
    append_decision(team)
    assert "E_LEDGER_EDIT" not in codes(team)


def test_history_text_in_live_doc(team):
    f = team / "docs/pnoa/verify-checklist.md"
    f.write_text(f.read_text() + "\n- [ ] V-99 threshold amended in round 3\n")
    assert "W_HISTORY_TEXT" in warns(team)


def test_long_line_flagged(team):
    f = team / "docs/pnoa/sprint-current.md"
    f.write_text(f.read_text() + "| T-77 | " + "x" * 1600 + " | todo |\n")
    assert "W_LINE_LENGTH" in warns(team)


def test_sprint_file_size_alert(team):
    f = team / "docs/pnoa/sprint-current.md"
    f.write_text(f.read_text() + ("| T-88 | done row text |\n" * 3000))
    assert "W_SPRINT_SIZE" in warns(team)
    assert codes(team) == set()


def test_owned_artifact_without_read_path(team):
    mutate_policy(team, lambda p: p["agents"]["qa-lead"]["owns"].append("${DOCS}/new-report.md"))
    assert "W_NO_READ_PATH" in warns(team)


def test_extra_primary_agent_warned(team):
    mutate_policy(team, lambda p: p["agents"]["qa-lead"].update(mode="primary"))
    assert "W_PRIMARY" in warns(team)


def test_migration_is_idempotent(team, capsys):
    sys.path.insert(0, str(team / "scripts/agents/migrations"))
    import importlib
    m = importlib.import_module("m001_read_path")
    m.ROOT = team
    m.main([])
    assert "0 change(s)" in capsys.readouterr().out


def test_spec_changed_after_seal(team):
    spec = team / "docs/pnoa/SPEC.md"
    spec.write_text(spec.read_text().replace("Córdoba", "Cordoba", 1))
    assert "E_SPEC_HASH" in codes(team)


def test_ledger_unknown_check(team):
    path = team / al.LEDGER_PATH
    ledger = json.loads(path.read_text())
    ledger["decisions"].append({"id": "D-9999", "decision": "x", "source": "y", "check": "E_NOPE", "status": "active"})
    path.write_text(json.dumps(ledger))
    assert "E_LEDGER" in codes(team)


def test_command_to_unknown_agent(team):
    (team / ".opencode/commands/bad.md").write_text("---\nagent: nobody\n---\nx\n")
    assert "E_COMMANDS" in codes(team)


def test_every_code_has_a_test():
    text = Path(__file__).read_text()
    runtime_only = {"E_MODEL_UNAVAILABLE", "E_RUNTIME_DRIFT", "W_PENDING_CHECK"}  # runtime / always present in a fresh team
    missing = [c for c in check_policy.CODES if c not in runtime_only and f'"{c}"' not in text]
    assert not missing, f"codes without a test: {missing}"


def test_every_agent_has_a_prompt_and_pack_sections():
    policy = al.load_policy(REPO)
    sections = al.spec_sections((REPO / al.SPEC_PATH).read_text())
    for name, a in policy["agents"].items():
        assert (REPO / al.PROMPTS_DIR / f"{name}.md").exists(), name
        for num in a["pack"]:
            assert num in sections, (name, num)


# --------------------------------------------------------------------------- check_subagents

def make_store(path: Path, cases: dict):
    con = sqlite3.connect(path)
    con.execute("create table session (id text, parent_id text, title text, directory text, time_created int, time_updated int)")
    con.execute("create table message (id text, session_id text, data text, time_created int)")
    con.execute("create table part (id text, message_id text, session_id text, data text)")
    con.execute("insert into session values ('root', null, 'root', '/x', 1, 100)")
    t = 10
    for sid, (info, parts) in cases.items():
        t += 1
        con.execute("insert into session values (?, 'root', ?, '/x', ?, ?)", (sid, sid, t, t))
        con.execute("insert into message values (?, ?, ?, ?)", (f"m-{sid}", sid, json.dumps(info), t))
        for i, prt in enumerate(parts):
            con.execute("insert into part values (?, ?, ?, ?)", (f"p-{sid}-{i}", f"m-{sid}", sid, json.dumps(prt)))
    con.commit()
    con.close()


def test_subagent_failures_detected(tmp_path, capsys):
    done = {"created": 1, "completed": 2}
    db = tmp_path / "opencode.db"
    make_store(db, {
        "ok": ({"role": "assistant", "finish": "stop", "time": done}, [{"type": "text", "text": "done"}]),
        "trunc": ({"role": "assistant", "finish": "length", "time": done}, [{"type": "text", "text": "partial"}]),
        "err": ({"role": "assistant", "error": {"name": "X", "data": {"message": "boom"}}, "time": done}, []),
        "empty": ({"role": "assistant", "finish": "stop", "time": done}, [{"type": "reasoning", "text": "thinking"}]),
    })
    rc = check_subagents.main(["--db", str(db), "--session", "root"])
    out = capsys.readouterr().out
    assert rc == 1
    for word in ("OK", "TRUNCATED", "ERROR", "EMPTY"):
        assert word in out


def test_subagent_all_ok(tmp_path):
    db = tmp_path / "opencode.db"
    make_store(db, {"ok": ({"role": "assistant", "finish": "stop", "time": {"created": 1, "completed": 2}},
                           [{"type": "text", "text": "done"}])})
    assert check_subagents.main(["--db", str(db), "--session", "root"]) == 0


# --------------------------------------------------------------------------- closure_audit

def git(root, *args):
    subprocess.run(["git", *args], cwd=root, check=True, capture_output=True,
                   env={"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t",
                        "GIT_COMMITTER_EMAIL": "t@t", "PATH": "/usr/bin:/bin"})


def test_closure_audit_blocks_open_rows_and_foreign_commits(team):
    git(team, "init", "-q", "-b", "pnoa/sprint-0")
    git(team, "add", "-A")
    git(team, "commit", "-q", "-m", "base")
    git(team, "checkout", "-q", "-b", "t15-wip")
    (team / "x.txt").write_text("x")
    git(team, "add", "x.txt")
    git(team, "commit", "-q", "-m", "wip")
    sha = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=team, capture_output=True, text=True).stdout.strip()
    git(team, "checkout", "-q", "pnoa/sprint-0")
    sprint = team / "docs/pnoa/sprint-current.md"
    sprint.write_text(sprint.read_text() + f"\n| T-99 | laz-specialist | preprocess-lead | 9 | f | t commit: {sha} | done |\n")
    assert closure_audit.main(["--root", str(team), "--sprint-branch", "pnoa/sprint-0"]) == 1


def test_closure_audit_fails_when_report_relies_on_pending_check(team, capsys):
    git(team, "init", "-q", "-b", "pnoa/sprint-0")
    git(team, "add", "-A")
    git(team, "commit", "-q", "-m", "base")
    sprint = team / "docs/pnoa/sprint-current.md"
    sprint.write_text(sprint.read_text().replace("| todo |", "| done |"))
    report = team / "docs/pnoa/closure/report.md"
    report.write_text("Raw immutability holds (D-0012).")
    rc = closure_audit.main(["--root", str(team), "--sprint-branch", "pnoa/sprint-0", "--report", "docs/pnoa/closure/report.md"])
    out = capsys.readouterr().out
    assert rc == 1 and "D-0012" in out and "relies on it" in out

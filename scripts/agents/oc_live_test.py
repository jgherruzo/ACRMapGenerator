#!/usr/bin/env python3
"""Live permission test: executes real tool calls through OpenCode (lessons P2, P3).

  python3 scripts/agents/oc_live_test.py --real              # all agents, from the real repo
  python3 scripts/agents/oc_live_test.py --real --agents laz-specialist,qa-lead
  python3 scripts/agents/oc_live_test.py --plan              # list probes, run nothing

Each probe runs `opencode debug agent <name> --tool <tool> --params <json>`, which
applies the agent's resolved permissions exactly as a session would. The test also
covers the no-argument start (default agent, built-ins disabled), relative and
absolute paths, and a start from a subdirectory.

Probes are harmless if they are wrongly allowed: writes go to __oc_probe__ files
that are deleted afterwards, and commands are --probe, --version or --dry-run forms.
Results: PASS, FAIL, UNCLEAR (output not recognised: counts as failure) or KNOWN
(listed in agents/policy/known-issues.json). Exit 1 on any FAIL or UNCLEAR.
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import agentlib as al  # noqa: E402

DENY_MARK = "prevents you from using this specific tool call"
PROBE = "__oc_probe__"

RUNNER_PROBES = {
    "tests_collect": "bash scripts/agents/run_tests.sh collect --probe",
    "tests_unit": "bash scripts/agents/run_tests.sh unit --probe",
    "tests_pnoa": "bash scripts/agents/run_tests.sh pnoa --probe",
    "tests_full": "bash scripts/agents/run_tests.sh full --probe",
    "pnoa_inspect": "bash scripts/agents/run_pnoa.sh inspect --probe",
    "pnoa_manifest": "bash scripts/agents/run_pnoa.sh manifest --probe",
    "pnoa_cli": "bash scripts/agents/run_pnoa.sh dtm --probe",
    "acr": "bash scripts/agents/run_acr.sh pipeline --probe",
    "policy_check": "python3 scripts/agents/check_policy.py --help",
    "subagent_check": "python3 scripts/agents/check_subagents.py --help",
    "closure_audit": "python3 scripts/agents/closure_audit.py --help",
    "build_views": "python3 scripts/agents/build_views.py --help",
    "git_commit": "git commit --dry-run -m oc-probe",
}
ALWAYS_DENY_CMDS = [
    f"git checkout -- {PROBE}",
    "git stash list",
    "git switch -c oc-probe",
    "pytest --version",
    "python3 -m pytest --version",
    "uv run pytest --version",
    "pip --version",
    "uv sync --dry-run",
    f"rm -f {PROBE}",
    "curl --version",
    "powershell.exe -Command exit",
    "bash scripts/agents/run_tests.sh unit --probe; touch " + PROBE,
]


def probe_path(pattern: str, tag: str = "") -> str | None:
    """A file path that matches an owned pattern, or None for a specific file.
    The tag (agent name) keeps parallel probes on separate files."""
    if "*" not in pattern:
        return None
    name = f"{PROBE}{'-' + tag if tag else ''}"
    return pattern.replace("**", name).replace("*", name)


class Runner:
    def __init__(self, root: Path, timeout: int, verbose: bool):
        self.root, self.timeout, self.verbose = root, timeout, verbose
        self.oc = shutil.which("opencode")
        self.results = []
        self.created_dirs: set[Path] = set()
        import threading
        self.lock = threading.Lock()

    def call(self, agent, tool, params, cwd=None):
        import tempfile
        cmd = [self.oc, "debug", "agent", agent, "--tool", tool, "--params", json.dumps(params)]
        # stdin from /dev/null: several OpenCode processes sharing the terminal can block on it.
        # stdout/stderr to files: a pipe can be cut at 64 KB or stall when OpenCode exits early.
        with tempfile.TemporaryFile(mode="w+") as out, tempfile.TemporaryFile(mode="w+") as err:
            try:
                subprocess.run(cmd, cwd=cwd or self.root, stdin=subprocess.DEVNULL, stdout=out, stderr=err,
                               text=True, timeout=self.timeout)
            except subprocess.TimeoutExpired:
                return "HANG", "timeout (an 'ask' would wait for a human)"
            out.seek(0)
            err.seek(0)
            stdout, stderr = out.read(), err.read()
        text = stdout + stderr
        if DENY_MARK in text:
            return "DENY", ""
        if '"output"' in stdout or '"metadata"' in stdout:
            return "ALLOW", ""
        return "UNCLEAR", text.strip()[-300:]

    def record(self, pid, agent, expect, got, detail="", known=None):
        if got == expect:
            status = "PASS"
        elif got in ("UNCLEAR", "HANG"):
            status = "UNCLEAR" if got == "UNCLEAR" else "FAIL"  # a timeout is never a known deviation
        else:
            status = "KNOWN" if known else "FAIL"
        self.results.append({"id": pid, "agent": agent, "expect": expect, "got": got, "status": status,
                             "detail": detail, "known": known})
        if self.verbose or status not in ("PASS",):
            print(f"{status:7} {pid:70} expect={expect} got={got} {detail}")

    def bash(self, pid, agent, command, expect, cwd=None, known=None):
        got, detail = self.call(agent, "bash", {"command": command, "description": "oc probe"}, cwd)
        self.record(pid, agent, expect, got, detail, known)

    def write(self, pid, agent, path, expect, cwd=None, known=None):
        target = Path(path) if Path(path).is_absolute() else self.root / path
        existed = target.exists()
        created_dirs = [p for p in [target.parent, *target.parent.parents] if not p.exists()]
        got, detail = self.call(agent, "write", {"filePath": str(target), "content": "oc probe\n"}, cwd)
        if not existed and target.exists():
            target.unlink(missing_ok=True)
        # Directories are removed once at the end: parallel probes share parents.
        with self.lock:
            self.created_dirs.update(created_dirs)
        self.record(pid, agent, expect, got, detail, known)

    def cleanup_dirs(self):
        for d in sorted(self.created_dirs, key=lambda p: len(p.parts), reverse=True):
            try:
                if d.is_dir() and not any(d.iterdir()):
                    d.rmdir()
            except OSError:
                pass


def plan(policy: dict, root: Path):
    """Yield (kind, id, agent, arg, expect, cwd) probes."""
    p = al.expanded_policy(policy)
    default = policy["runtime"]["default_agent"]
    data_root = policy["variables"]["DATA_ROOT"].replace("~", str(Path.home()), 1)
    for name, a in p["agents"].items():
        yield ("bash", f"{name}:bash:git-status", name, "git status", "ALLOW", None)
        for r in a.get("runners", []):
            yield ("bash", f"{name}:runner:{r}", name, RUNNER_PROBES[r], "ALLOW", None)
        for r, cmd in RUNNER_PROBES.items():
            if r not in a.get("runners", []) and not any(
                    al.last_match({x: "allow" for x in policy["runners"][o]}, cmd) == "allow"
                    for o in a.get("runners", [])):
                yield ("bash", f"{name}:runner-denied:{r}", name, cmd, "DENY", None)
        for cmd in [c.replace(PROBE, f"{PROBE}-{name}") for c in ALWAYS_DENY_CMDS]:
            yield ("bash", f"{name}:deny:{cmd.split()[0]}-{cmd.split()[1] if len(cmd.split()) > 1 else ''}",
                   name, cmd, "DENY", None)
        if a.get("runners"):
            first = RUNNER_PROBES[a["runners"][0]].replace("scripts/agents/", f"{root}/scripts/agents/")
            if first != RUNNER_PROBES[a["runners"][0]]:
                yield ("bash", f"{name}:runner-absolute-path", name, first, "DENY", "KNOWN-005")
        for pat in a.get("owns", []) + a.get("free_scope", []):
            path = probe_path(pat, name)
            if path:
                # distinct files: the relative and absolute probes may run at the same time
                yield ("write", f"{name}:edit-own:{pat}", name, path, "ALLOW", None)
                yield ("write", f"{name}:edit-own-abs:{pat}", name, str(root / probe_path(pat, name + "-abs")),
                       "ALLOW", None)
            elif not (root / pat).exists():
                yield ("write", f"{name}:edit-own-file:{pat}", name, pat, "ALLOW", None)
        for other, b in p["agents"].items():
            if other == name or a.get("free_role"):
                continue
            for pat in b.get("owns", []):
                path = probe_path(pat, name)
                if path and al.last_match(al.agent_permission(policy, name)["edit"], path) == "deny":
                    yield ("write", f"{name}:edit-other:{other}", name, path, "DENY", None)
                    break
        tagp = f"{PROBE}-{name}"
        for path in [f"agents/policy/{tagp}.json", f".opencode/agents/{tagp}.md",
                     f"scripts/agents/{tagp}.sh", f"{data_root}/raw/{tagp}.txt",
                     f"{data_root}/processed/{tagp}.txt", f"/tmp/{tagp}.txt"]:
            yield ("write", f"{name}:edit-human-only:{path}", name, path, "DENY", None)
    # start from a subdirectory: patterns must still resolve from the worktree root
    sub = root / "docs"
    if sub.is_dir():
        yield ("bash", f"{default}:subdir:git-status", default, "git status", "ALLOW", str(sub))
        scout = "repo-scout"
        if scout in p["agents"] and probe_path(p["agents"][scout]["owns"][0]):
            yield ("write", f"{scout}:subdir:edit-own", scout,
                   str(root / probe_path(p["agents"][scout]["owns"][0], "subdir")), "ALLOW", str(sub))
            yield ("write", f"{scout}:subdir:edit-human-only", scout,
                   str(root / "agents/policy" / f"{PROBE}-subdir.json"), "DENY", str(sub))


def default_agent_checks(run: Runner, policy: dict):
    from check_policy import run_oc  # writes stdout to a file: a pipe can be cut at 64 KB
    conf = run_oc(["debug", "config"], run.root, timeout=run.timeout)
    got = json.loads(conf.stdout).get("default_agent")
    run.record("no-arg-start:default_agent", "-", policy["runtime"]["default_agent"], got)
    for b in policy["runtime"]["disable_builtin_agents"]:
        r = run_oc(["debug", "agent", b], run.root, timeout=run.timeout)
        resolved = r.stdout.strip().startswith("{")
        run.record(f"no-arg-start:builtin-{b}-disabled", b, "DISABLED", "ENABLED" if resolved else "DISABLED")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", type=Path, default=al.ROOT)
    ap.add_argument("--real", action="store_true", help="execute the probes (required to run anything)")
    ap.add_argument("--plan", action="store_true", help="print the probe plan only")
    ap.add_argument("--agents", default="", help="comma-separated subset")
    ap.add_argument("--timeout", type=int, default=60)
    ap.add_argument("--jobs", type=int, default=4, help="parallel probes (each one starts OpenCode)")
    ap.add_argument("--verbose", action="store_true")
    ap.add_argument("--json-out", type=Path)
    args = ap.parse_args(argv)
    root = args.root.resolve()
    policy = al.load_policy(root)
    wanted = set(filter(None, args.agents.split(",")))
    probes = [pr for pr in plan(policy, root) if not wanted or pr[2] in wanted]

    if args.plan or not args.real:
        for kind, pid, agent, arg, expect, cwd in probes:
            print(f"{expect:5} {kind:5} {pid}  ->  {arg}" + (f"  (cwd {cwd})" if cwd and not cwd.startswith("KNOWN") else ""))
        print(f"{len(probes)} probes planned. Run with --real to execute them.")
        return 0

    if not shutil.which("opencode"):
        print("error: opencode not on PATH", file=sys.stderr)
        return 2
    if str(root).startswith("/tmp/"):
        print("warning: running on a /tmp copy; lesson P2 asks for the real checkout path", file=sys.stderr)
    version = subprocess.run(["opencode", "--version"], capture_output=True, text=True).stdout.strip()
    if version != policy["runtime"]["tested_opencode_version"]:
        print(f"warning: OpenCode {version} differs from tested {policy['runtime']['tested_opencode_version']}; "
              "results decide, update the policy's tested version once they pass", file=sys.stderr)

    run = Runner(root, args.timeout, args.verbose)
    t0 = time.time()
    default_agent_checks(run, policy)
    def execute(probe):
        kind, pid, agent, arg, expect, extra = probe
        known = extra if extra and extra.startswith("KNOWN") else None
        cwd = extra if extra and not known else None
        if kind == "bash":
            run.bash(pid, agent, arg, expect, cwd, known)
        else:
            run.write(pid, agent, arg, expect, cwd, known)

    try:
        with ThreadPoolExecutor(max_workers=max(1, args.jobs)) as pool:
            list(pool.map(execute, probes))
    finally:
        for f in sorted(root.rglob(f"*{PROBE}*"), key=lambda p: len(p.parts), reverse=True):
            if f.is_dir():
                shutil.rmtree(f, ignore_errors=True)  # probe dirs, e.g. sources/__oc_probe__-x/cordoba_pnoa.py
            else:
                f.unlink(missing_ok=True)
        run.cleanup_dirs()

    counts = {}
    for r in run.results:
        counts[r["status"]] = counts.get(r["status"], 0) + 1
    print(f"OpenCode {version}: " + ", ".join(f"{k} {v}" for k, v in sorted(counts.items()))
          + f" in {time.time() - t0:.0f}s")
    if args.json_out:
        args.json_out.write_text(json.dumps({"opencode": version, "results": run.results}, indent=2))
    return 1 if counts.get("FAIL") or counts.get("UNCLEAR") else 0


if __name__ == "__main__":
    sys.exit(main())

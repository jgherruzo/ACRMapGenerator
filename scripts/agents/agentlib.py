"""Shared library for the PNOA agent team tooling.

agents/policy/agent_policy.json is the single source of truth (lesson P1).
Everything an agent or OpenCode reads about the team is generated from it:
opencode.jsonc, .opencode/agents/*.md, docs/pnoa/agent-roster.md and
docs/pnoa/packs/*.md. check_policy.py regenerates in memory and fails on drift.

Stdlib only, so the checks run before any project environment exists.
"""
from __future__ import annotations

import fnmatch
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
POLICY_PATH = Path("agents/policy/agent_policy.json")
PROMPTS_DIR = Path("agents/prompts")
AGENTS_DIR = Path(".opencode/agents")
COMMANDS_DIR = Path(".opencode/commands")
CONFIG_PATH = Path("opencode.jsonc")
LEDGER_PATH = Path("docs/pnoa/decisions-ledger.yaml")
KNOWN_PATH = Path("agents/policy/known-issues.json")
SPEC_PATH = Path("docs/pnoa/SPEC.md")
ROSTER_PATH = Path("docs/pnoa/agent-roster.md")
PACKS_DIR = Path("docs/pnoa/packs")

GENERATED_BANNER = "GENERATED from agents/policy/agent_policy.json by scripts/agents/gen_agents.py. Do not edit; change the policy and regenerate."


# --------------------------------------------------------------------------- loading

def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def load_policy(root: Path = ROOT) -> dict:
    return load_json(root / POLICY_PATH)


def expand(value, variables: dict):
    """Expand ${VAR} in strings, recursively through lists and dicts."""
    if isinstance(value, str):
        def sub(m):
            name = m.group(1)
            if name not in variables:
                raise KeyError(f"unknown variable ${{{name}}}")
            return variables[name]
        return re.sub(r"\$\{([A-Z_]+)\}", sub, value)
    if isinstance(value, list):
        return [expand(v, variables) for v in value]
    if isinstance(value, dict):
        return {k: expand(v, variables) for k, v in value.items()}
    return value


def expanded_policy(policy: dict) -> dict:
    variables = dict(policy["variables"])
    out = dict(policy)
    out["common_permissions"] = expand(policy["common_permissions"], variables)
    out["agents"] = {n: expand(a, variables) for n, a in policy["agents"].items()}
    out["artifacts"] = expand(policy.get("artifacts", []), variables)
    out["history_free"] = expand(policy.get("history_free", []), variables)
    return out


def agent_model(policy: dict, agent: dict) -> str:
    return policy["models"]["tiers"][agent["tier"]]["model"]


def data_root_pattern(policy: dict) -> str:
    return policy["variables"]["DATA_ROOT"].rstrip("/") + "/**"


# --------------------------------------------------------------------------- permissions

def agent_permission(policy: dict, name: str) -> dict:
    """V1 permission object for one agent. Order matters: last match wins,
    so the catch-all deny comes first and the hard denies come last."""
    p = expanded_policy(policy)
    a = p["agents"][name]
    common = p["common_permissions"]
    runners = policy["runners"]

    perm: dict = {"*": "deny"}

    read = {pat: "allow" for pat in common["read_allow"]}
    read.update({pat: "deny" for pat in common["read_deny"]})
    read.update({pat: "allow" for pat in common["read_allow_after"]})
    perm["read"] = read
    for tool in common["tools_allow"]:
        perm[tool] = "allow"

    edit = {"*": "deny"}
    for pat in a.get("owns", []):
        edit[pat] = "allow"
    for pat in a.get("free_scope", []):
        edit[pat] = "allow"
    for pat in common["edit_always_deny"]:
        edit[pat] = "deny"
    perm["edit"] = edit

    bash = {"*": "deny"}
    for pat in common["bash_readonly"]:
        bash[pat] = "allow"
    for r in a.get("runners", []):
        for pat in runners[r]:
            bash[pat] = "allow"
    for pat in common["bash_always_deny"]:
        bash[pat] = "deny"
    perm["bash"] = bash

    ext = {"*": "deny"}
    if a.get("data_read"):
        ext[data_root_pattern(policy)] = "allow"
    perm["external_directory"] = ext

    task = {"*": "deny"}
    for t in a.get("task", []):
        task[t] = "allow"
    perm["task"] = task

    skill = {"*": "deny"}
    for s in a.get("skills", []):
        skill[s] = "allow"
    perm["skill"] = skill

    perm["webfetch"] = "allow" if a.get("webfetch") else "deny"
    perm["websearch"] = "allow" if a.get("webfetch") else "deny"
    perm["question"] = "allow" if a.get("question") else "deny"
    perm["doom_loop"] = "deny"
    return perm


def build_config(policy: dict) -> dict:
    rt = policy["runtime"]
    cfg: dict = {
        "$schema": "https://opencode.ai/config.json",
        "default_agent": rt["default_agent"],
        "small_model": policy["models"]["tiers"][rt["small_model_tier"]]["model"],
        # Director -> lead -> specialist needs 2 levels of nesting; OpenCode defaults to 1.
        "subagent_depth": rt.get("subagent_depth", 1),
        "permission": {"*": "deny"},
        "agent": {},
    }
    for builtin in rt["disable_builtin_agents"]:
        cfg["agent"][builtin] = {"disable": True}
    for name in policy["agents"]:
        cfg["agent"][name] = {"permission": agent_permission(policy, name)}
    return cfg


def render_config(policy: dict) -> str:
    body = json.dumps(build_config(policy), indent=2, ensure_ascii=False)
    return f"// {GENERATED_BANNER}\n{body}\n"


def parse_jsonc(text: str) -> dict:
    lines = [ln for ln in text.splitlines() if not ln.lstrip().startswith("//")]
    return json.loads("\n".join(lines))


# --------------------------------------------------------------------------- agent files

def _bullets(items, empty="none"):
    items = list(items)
    if not items:
        return f"- {empty}\n"
    return "".join(f"- `{i}`\n" for i in items)


def render_access(policy: dict, name: str) -> str:
    p = expanded_policy(policy)
    a = p["agents"][name]
    runners = policy["runners"]
    tier = policy["models"]["tiers"][a["tier"]]
    out = ["## Access (generated)\n\n"]
    out.append(f"Group `{a['group']}`, level {a['level']}, tier `{a['tier']}` ({tier['model']}).\n\n")
    out.append("**You are the sole writer of:**\n\n" + _bullets(a.get("owns", [])) + "\n")
    if a.get("free_role"):
        out.append("**Free-role scope (declared exception to one-writer-per-file):**\n\n"
                   + _bullets(a.get("free_scope", [])) + "\n")
    if a.get("existing_files"):
        out.append("**Existing upstream files you may change (minimal diff, reviewed):**\n\n"
                   + _bullets(a["existing_files"]) + "\n")
    cmds = [pat for r in a.get("runners", []) for pat in runners[r]]
    out.append("**Commands you may run (besides read-only git/ls/grep):**\n\n" + _bullets(cmds) + "\n")
    out.append("**You may delegate to:**\n\n" + _bullets(a.get("task", []), "nobody (report back to your caller)") + "\n")
    out.append("**Skills:**\n\n" + _bullets(a.get("skills", [])) + "\n")
    out.append("**Data root:** " + ("read-only access to `" + policy["variables"]["DATA_ROOT"] + "`; data is written only through runners." if a.get("data_read") else "no access.") + "\n\n")
    out.append("**Web:** " + ("allowed (official sources only)." if a.get("webfetch") else "denied.") + "\n\n")
    if a.get("tier_cap"):
        out.append(f"**Tier cap:** {a['tier_cap']}\n\n")
    out.append(f"**Your pack:** `{PACKS_DIR.as_posix()}/{name}.md`\n\n")
    if a.get("views"):
        out.append("**Your views:** " + ", ".join(f"`{VIEWS_DIR.as_posix()}/{v}.md`" for v in a["views"]) + "\n\n")
    out.append("Everything else is denied and you will not be asked. Do not request more access and do not "
               "work around a deny. If the task needs something outside your access, stop and report it to "
               "your caller, naming the owner from `docs/pnoa/agent-roster.md`.\n")
    return "".join(out)


def render_rules(policy: dict, name: str) -> str:
    a = policy["agents"][name]
    c = policy["concurrency"]
    rb = policy["reading_budget"]
    out = ["## Operating rules (generated)\n\n"]
    if name == policy["runtime"]["default_agent"]:
        out.append(f"- Concurrency: at most {c['director_parallel_tasks']} Task in flight at a time; "
                   f"a lead plus its subagents is at most {c['max_active_agents']} active agents.\n")
    elif a.get("task"):
        out.append(f"- Concurrency: at most {c['lead_parallel_tasks']} parallel Task calls; with you that is "
                   f"{c['max_active_agents']} active agents. Never more.\n")
    out.append(f"- Reading budget: {rb['rule']}\n")
    out.append("- Packs and views are generated and not normative. If one disagrees with the spec or the ledger, "
               "the source wins and you say so. If one is missing or STALE, read the named source section "
               "directly and say that you did.\n")
    if a.get("task"):
        fh = policy["failure_handling"]
        out.append(f"- Failure detection: {fh['detect']}\n")
        for i, step in enumerate(fh["steps"], 1):
            out.append(f"  {i}. {step}\n")
    else:
        out.append("- Do not deliberate at length. Implement or answer the smallest thing that satisfies your task row, "
                   "then return a short result: files changed, commands run with exit codes, open questions.\n")
    out.append("- Shared working tree: never switch branches, stash, reset, restore or clean.\n")
    out.append("- Tests and data commands only through `scripts/agents/run_*.sh`.\n")
    return "".join(out)


def render_agent_md(policy: dict, name: str, root: Path = ROOT) -> str:
    a = policy["agents"][name]
    body = (root / PROMPTS_DIR / f"{name}.md").read_text(encoding="utf-8").strip()
    fm = (f"---\ndescription: {a['description']}\nmode: {a['mode']}\n"
          f"model: {agent_model(policy, a)}\n---\n")
    return (fm + f"<!-- {GENERATED_BANNER} -->\n\n" + body + "\n\n"
            + render_access(policy, name) + "\n" + render_rules(policy, name))


# --------------------------------------------------------------------------- roster and packs

def render_roster(policy: dict) -> str:
    p = expanded_policy(policy)
    lines = [f"<!-- {GENERATED_BANNER} -->\n", "# Agent roster and file ownership\n\n",
             "| Agent | Group | Level | Model | Delegates to |\n| --- | --- | --- | --- | --- |\n"]
    for n, a in p["agents"].items():
        lines.append(f"| `{n}` | {a['group']} | {a['level']} | `{agent_model(policy, a)}` | "
                     f"{', '.join(a.get('task', [])) or '-'} |\n")
    lines.append("\n## Ownership (one writer per artifact)\n\n| Path | Writer |\n| --- | --- |\n")
    for n, a in p["agents"].items():
        for pat in a.get("owns", []):
            lines.append(f"| `{pat}` | `{n}` |\n")
    lines.append("\n## Declared exceptions (free-role agents)\n\n")
    for n, a in p["agents"].items():
        if a.get("free_role"):
            lines.append(f"- `{n}` may also edit: " + ", ".join(f"`{s}`" for s in a["free_scope"]) + "\n")
    lines.append("\n## Human-only files\n\n")
    for pat in p["common_permissions"]["edit_always_deny"]:
        lines.append(f"- `{pat}`\n")
    lines.append("\n## Model tiers\n\n| Tier | Model | Fallback | Window (tokens) | Why |\n| --- | --- | --- | --- | --- |\n")
    for t, m in policy["models"]["tiers"].items():
        lines.append(f"| {t} | `{m['model']}` | `{m['fallback']}` | {m.get('context_tokens', '?')} | {m['why']} |\n")
    if p.get("artifacts"):
        lines.append("\n## Read path (who reads what, through which view)\n\n"
                     "| Artifact | Writer | Readers | How they read it |\n| --- | --- | --- | --- |\n")
        for art in p["artifacts"]:
            lines.append(f"| `{art['path']}` | {art['writer']} | {', '.join(art['readers'])} | {art['via']} |\n")
    return "".join(lines)


def spec_sections(spec_text: str) -> dict:
    """Map section number ('9', '9.4', '4.2') to its text, children included."""
    lines = spec_text.splitlines(keepends=True)
    heads = []
    for i, ln in enumerate(lines):
        m = re.match(r"^(#{2,3}) (\d+(?:\.\d+)?)[ .]", ln)
        if m:
            heads.append((i, len(m.group(1)), m.group(2)))
    out = {}
    for idx, (i, level, num) in enumerate(heads):
        end = len(lines)
        for j, lvl2, _ in heads[idx + 1:]:
            if lvl2 <= level:
                end = j
                break
        out[num] = "".join(lines[i:end])
    return out


# --------------------------------------------------------------------------- ledger

def load_ledger(root: Path = ROOT) -> dict:
    return json.loads((root / LEDGER_PATH).read_text(encoding="utf-8"))


def effective_ledger(ledger: dict) -> dict:
    """Derive each decision's current state without editing it (append-only ledger).

    A later entry may carry `supersedes: [ids]` (it replaces them) or
    `completes: id` plus a `check` (it gives a pending decision its check).
    Returns id -> {"entry", "status", "check", "superseded_by", "completed_by"}.
    """
    out = {}
    for d in ledger["decisions"]:
        out[d["id"]] = {"entry": d, "status": d.get("status", "active"), "check": d.get("check", ""),
                        "superseded_by": None, "completed_by": None}
    for d in ledger["decisions"]:
        for old in d.get("supersedes", []) or []:
            if old in out:
                out[old]["status"] = "superseded"
                out[old]["superseded_by"] = d["id"]
        done = d.get("completes")
        if done in out and out[done]["status"] == "pending_check":
            out[done]["status"] = "active"
            out[done]["check"] = d.get("check", "")
            out[done]["completed_by"] = d["id"]
    return out


def binding(ledger: dict) -> list:
    """Decisions that bind today: not superseded, and not mere completions."""
    eff = effective_ledger(ledger)
    return [e for e in eff.values()
            if e["status"] in ("active", "pending_check") and not e["entry"].get("completes")]


# --------------------------------------------------------------------------- views (packs and decision views)

VIEWS_DIR = Path("docs/pnoa/views")
BINDING_VIEW = VIEWS_DIR / "binding-decisions.md"


def view_header(title: str, sources: dict, fallback: str) -> str:
    """Every view names its sources with sha256 and says it is not normative (lesson P-views)."""
    lines = [f"<!-- {GENERATED_BANNER} -->\n",
             f"<!-- view-sources: {json.dumps(sources, sort_keys=True)} -->\n",
             f"# {title}\n\n",
             "> Generated view, not normative. If it disagrees with its source, the source wins: "
             "say so in your report. If this view is missing or reported STALE, "
             f"{fallback} and say that you did.\n\n"]
    return "".join(lines)


def view_sources(text: str) -> dict:
    m = re.search(r"<!-- view-sources: (\{.*?\}) -->", text)
    return json.loads(m.group(1)) if m else {}


def _decision_line(e: dict) -> str:
    d = e["entry"]
    status = e["status"]
    check = e["check"] or "-"
    return f"| {d['id']} | {d['decision']} | {check} | {status} | {d.get('source', '')} |\n"


def render_binding_view(root: Path, ledger: dict) -> str:
    src = {LEDGER_PATH.as_posix(): sha256_file(root / LEDGER_PATH)}
    out = [view_header("Binding decisions", src,
                       f"read `{LEDGER_PATH.as_posix()}` and ignore superseded entries"),
           "| Id | Decision | Check | Status | Source |\n| --- | --- | --- | --- | --- |\n"]
    out += [_decision_line(e) for e in binding(ledger)]
    return "".join(out)


def spec_sections(spec_text: str) -> dict:
    """Map section number ('9', '9.4', '4.2') to its text, children included."""
    lines = spec_text.splitlines(keepends=True)
    heads = []
    for i, ln in enumerate(lines):
        m = re.match(r"^(#{2,3}) (\d+(?:\.\d+)?)[ .]", ln)
        if m:
            heads.append((i, len(m.group(1)), m.group(2)))
    out = {}
    for idx, (i, level, num) in enumerate(heads):
        end = len(lines)
        for j, lvl2, _ in heads[idx + 1:]:
            if lvl2 <= level:
                end = j
                break
        out[num] = "".join(lines[i:end])
    return out


def render_pack(policy: dict, name: str, root: Path, spec_text: str, ledger: dict) -> str:
    sections = spec_sections(spec_text)
    a = policy["agents"][name]
    src = {SPEC_PATH.as_posix(): sha256_file(root / SPEC_PATH),
           LEDGER_PATH.as_posix(): sha256_file(root / LEDGER_PATH)}
    nums = ", ".join(a.get("pack", []))
    parts = [view_header(f"Pack for `{name}`", src, f"read sections {nums} of `{SPEC_PATH.as_posix()}` directly")]
    for num in a.get("pack", []):
        if num not in sections:
            raise KeyError(f"pack of {name}: spec section {num} not found")
        parts.append(sections[num].rstrip() + "\n\n")
    scoped = [e for e in binding(ledger) if name in (e["entry"].get("scope") or [])]
    if scoped:
        parts.append("## Binding decisions for your role\n\n| Id | Decision | Check | Status | Source |\n"
                     "| --- | --- | --- | --- | --- |\n")
        parts += [_decision_line(e) for e in scoped]
    return "".join(parts)


def view_files(policy: dict, root: Path = ROOT) -> dict:
    """Views built from sources agents keep changing (spec, ledger). build_views.py writes them."""
    spec_text = (root / SPEC_PATH).read_text(encoding="utf-8")
    ledger = load_ledger(root)
    files = {BINDING_VIEW.as_posix(): render_binding_view(root, ledger)}
    for name in policy["agents"]:
        files[(PACKS_DIR / f"{name}.md").as_posix()] = render_pack(policy, name, root, spec_text, ledger)
    return files


def config_files(policy: dict, root: Path = ROOT) -> dict:
    """Files that only change when the human changes the policy. gen_agents.py writes them."""
    files = {CONFIG_PATH.as_posix(): render_config(policy),
             ROSTER_PATH.as_posix(): render_roster(policy)}
    for name in policy["agents"]:
        files[(AGENTS_DIR / f"{name}.md").as_posix()] = render_agent_md(policy, name, root)
    return files


def generated_files(policy: dict, root: Path = ROOT) -> dict:
    return {**config_files(policy, root), **view_files(policy, root)}


# --------------------------------------------------------------------------- reading budget (tokens)

def est_tokens(text: str, chars_per_token: float = 4.0) -> int:
    """Estimate only (KNOWN-006): real tokenizers differ by model and language."""
    return int(len(text) / chars_per_token) + 1


def mandatory_reading(policy: dict, name: str, root: Path = ROOT) -> list:
    """(path, text) of everything an agent must read before working."""
    a = policy["agents"][name]
    paths = [Path("AGENTS.md"), AGENTS_DIR / f"{name}.md", PACKS_DIR / f"{name}.md"]
    paths += [VIEWS_DIR / f"{v}.md" for v in a.get("views", [])]
    out = []
    for p in paths:
        f = root / p
        out.append((p.as_posix(), f.read_text(encoding="utf-8") if f.exists() else ""))
    return out


# --------------------------------------------------------------------------- static evaluation

def last_match(rules: dict, value: str, default: str = "deny") -> str:
    """Static last-match evaluation of a V1 rule object. Used only to plan
    probes and to explain results; the live test is the authority (lesson P3)."""
    if isinstance(rules, str):
        return rules
    result = default
    for pat, action in rules.items():
        if fnmatch.fnmatchcase(value, pat.replace("**", "*")):
            result = action
    return result


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()

# PNOA Córdoba agent team for ACRMapGenerator

An OpenCode agent team that implements `docs/pnoa/SPEC.md` using only free OpenCode Zen models. Copy this overlay into your ACRMapGenerator checkout (your fork). The checkout may live on C: so the Windows builder sees it; OpenCode, Python venvs and LiDAR data run from WSL's Linux filesystem (the runners refuse venvs or data under /mnt).

## What is in the overlay

| Path | What | Who edits it |
| --- | --- | --- |
| `agents/policy/agent_policy.json` | Source of truth: agents, models, access, ownership, runners | Human |
| `agents/prompts/*.md` | Role text of each agent | Human |
| `agents/policy/known-issues.json` | Known holes, recorded instead of hidden | Human |
| `opencode.jsonc`, `.opencode/agents/*.md`, `docs/pnoa/agent-roster.md`, `docs/pnoa/packs/*.md` | Generated from the policy | Nobody (regenerate) |
| `.opencode/commands/*.md` | `/recon`, `/source-check`, `/plan-sprint`, `/execute`, `/verify-loop`, `/preview`, `/stage-build`, `/closure-audit`, `/policy-check` | Human |
| `AGENTS.md` | Global rules every agent reads | Human |
| `scripts/agents/` | Generator, checkers, live test, runners | Human |
| `docs/pnoa/` | Sealed spec, ledger, sprint file, checklist, reports | Agents, one writer per file |
| `tests/agents/` | Tests for the team tooling (one per E_* check) | Human |

## Setup (once)

```bash
# 1. Copy the overlay into the checkout and ignore machine files
cp -r pnoa-agent-team/. ~/src/ACRMapGenerator/
cd ~/src/ACRMapGenerator
cat >> .gitignore <<'EOF'
scripts/agents/runner.env
tools/pnoa_preprocessor/config.local.yaml
**/__oc_probe__*
EOF

# 2. Runner settings (data root outside the repo, envs, ACR commands later)
cp scripts/agents/runner.env.example scripts/agents/runner.env
bash scripts/agents/setup_data_root.sh
# (after Phase 2 creates config.example.yaml: copy it to tools/pnoa_preprocessor/config.local.yaml)

# 3. Point the policy at your data root and regenerate
python3 scripts/agents/gen_agents.py --set DATA_ROOT=$HOME/data/cordoba_pnoa

# 4. Skills (optional but recommended, see below), then checks
python3 scripts/agents/check_policy.py --runtime
python3 scripts/agents/oc_live_test.py --real --jobs 6
python3 -m pytest -q tests/agents

# 5. Sprint branch and start
git switch -c pnoa/sprint-0 && git add -A && git commit -m "PNOA agent team"
opencode            # starts pnoa-director (default agent)
```

Inside OpenCode: `/recon`, then follow the director's gates.

## Free models

Free models come and go. If `check_policy.py --runtime` reports `E_MODEL_UNAVAILABLE`, swap the tier and regenerate:

```bash
python3 scripts/agents/gen_agents.py --tier coder=opencode/glm-5.3-flash-free
```

## Skills

Install into `.opencode/skills/` (OpenCode also reads `.claude/skills/` and `.agents/skills/`). Each agent only sees the skills its policy row allows.

```bash
npx skills add https://github.com/muend/geoai-skills --skill point-cloud-lidar
npx skills add https://github.com/muend/geoai-skills --skill terrain-hydrology
npx skills add https://github.com/muend/geoai-skills --skill geo-data-engineering
npx skills add https://github.com/isaaccorley/geospatial-skills --skill gdal
opencode debug skill     # confirm the ids match the policy
```

Read each SKILL.md before committing it. A skill is guidance, not authority: the sealed spec and the ledger win.

## After every OpenCode upgrade

```bash
python3 scripts/agents/check_policy.py --runtime
python3 scripts/agents/oc_live_test.py --real
python3 scripts/agents/check_subagents.py --selftest
```

Then update `runtime.tested_opencode_version` in the policy.

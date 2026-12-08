# Policy variable proposals (Phase 0, T-02)

Owner: spec-keeper. Only the human edits agents/policy/agent_policy.json; spec-keeper proposes here and the human applies changes via gen_agents.py. Variable names from agents/policy/agent_policy.json lines 18-25 (the `variables` block). Evidence: docs/pnoa/recon/recon-notes.md (T-00), docs/pnoa/verify/baseline.md (T-01).

## Variable-by-variable

| Variable | Current value | Proposed value | Justification (evidence) |
|---|---|---|---|
| PREPROC_PKG | tools/pnoa_preprocessor | keep | run_pnoa.sh runs `python -m pnoa_preprocessor.cli` inside `uv run --frozen --project tools/pnoa_preprocessor` (recon-notes.md :316-317); SPEC section 7 prefers a separate package; the package still does not exist (recon-notes.md :329) — the value is right, implementation is pending. |
| PREPROC_MOD | tools/pnoa_preprocessor/src/pnoa_preprocessor | keep | preprocess-lead owns ${PREPROC_MOD}/__init__.py, config.py, cli.py (agent_policy.json :349-351); the src layout is consistent with run_pnoa.sh :35; the actual layout is UNCONFIRMED until the package exists. |
| PREPROC_CLI | scripts/pnoa | keep | scripts/pnoa/ is referenced for README, config.example.yaml, inspect_laz.py ... (recon-notes.md :360); preprocess-lead owns ${PREPROC_CLI}/*.py (agent_policy.json :355). |
| PREPROC_TESTS | tests/pnoa | keep | run_tests.sh unit/pnoa targets tests/pnoa (recon-notes.md :53-54); the directory does not exist yet (baseline.md :76); test-specialist owns ${PREPROC_TESTS}/** (agent_policy.json :546). |
| ACR_SRC | src/acr_map_generator | keep | EXISTS: package root (pyproject.toml; recon-notes.md :39); the cordoba_pnoa providers go under ${ACR_SRC}/sources/*/cordoba_pnoa.py (agent_policy.json :522-524). |
| DOCS | docs/pnoa | keep | EXISTS: recon-notes.md source tree; spec-keeper owns ${DOCS}/decisions-ledger.yaml, implementation-map.md, verify-checklist.md, policy-proposals.md, closure/** (agent_policy.json :245-250). |
| DATA_ROOT | /home/pepe_/data/cordoba_pnoa | `~/data/cordoba_pnoa` | Human gate instruction 2026-12-08: works on both of the human's machines. run_pnoa.sh rejects PNOA_DATA_ROOT on /mnt, so runner.env (gitignored, human-created outside /mnt) must set DATA_ROOT on each machine; runner.env application is human-only (see ledger D-0027). |

DATA_ROOT proposed value changes to `~/data/cordoba_pnoa`; all other proposed values remain "keep" (current values supported by recon/baseline evidence).

## Copy-paste commands for the human

The commands below re-affirm the current values (no-ops if already set). Run them only if you want to confirm, then regenerate the agents:

```
python3 scripts/agents/gen_agents.py --set PREPROC_PKG=tools/pnoa_preprocessor
python3 scripts/agents/gen_agents.py --set PREPROC_MOD=tools/pnoa_preprocessor/src/pnoa_preprocessor
python3 scripts/agents/gen_agents.py --set PREPROC_CLI=scripts/pnoa
python3 scripts/agents/gen_agents.py --set PREPROC_TESTS=tests/pnoa
python3 scripts/agents/gen_agents.py --set ACR_SRC=src/acr_map_generator
python3 scripts/agents/gen_agents.py --set DOCS=docs/pnoa
python3 scripts/agents/gen_agents.py --set DATA_ROOT=~/data/cordoba_pnoa
```

After any edit to agent_policy.json, run `python3 scripts/agents/gen_agents.py` (without --set) to regenerate `.opencode/agents/*.md` and `docs/pnoa/packs/**` from the policy. I do not edit agent_policy.json, opencode.jsonc, docs/pnoa/agent-roster.md or docs/pnoa/packs/** (human-only, edit_always_deny).

## Gate notes (2026-12-08)

- implementation-map.md: approved by human at Phase 0 gate; no changes required.

Items still open at the Phase 0 gate: DATA_ROOT is not configured (runner.env missing; runner.env.example :5); provider ids, CNIG tile IDs, CRS/vertical datum for Córdoba, canopy requirement and the Windows build remain UNCONFIRMED (see docs/pnoa/implementation-map.md and decisions-ledger D-0015).

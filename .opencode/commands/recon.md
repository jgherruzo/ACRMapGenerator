---
description: Phase 0 - repository reconnaissance and implementation map
agent: pnoa-director
---
Run Phase 0 of docs/pnoa/SPEC.md (section 6). Sequentially:

1. Task repo-scout: produce docs/pnoa/recon/recon-notes.md.
2. Task qa-lead: run `bash scripts/agents/run_tests.sh collect` and record the existing test inventory and baseline in docs/pnoa/verify/baseline.md (no full run yet unless repo-scout says it is cheap).
3. Task spec-keeper: from the recon notes, write docs/pnoa/implementation-map.md, the first ledger entries (provider paths, packaging decision, test command), and docs/pnoa/policy-proposals.md with the variable values the policy needs.
4. Stop. Ask the human to review the map and apply the proposals with `python3 scripts/agents/gen_agents.py --set VAR=value` before Phase 1.

$ARGUMENTS

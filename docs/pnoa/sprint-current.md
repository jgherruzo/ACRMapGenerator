# Sprint current

Writer: pnoa-director only. Agents find their row with `grep -n "T-xx" docs/pnoa/sprint-current.md`.
Sprint branch: `pnoa/sprint-0` (created by the human). Delivered rows record `commit: <sha>`.

## Phase 0: Recon

| T-id | Owner | Lead | Spec | Files | Acceptance | Status |
| --- | --- | --- | --- | --- | --- | --- |
| T-00 | repo-scout | pnoa-director | 6 | docs/pnoa/recon/recon-notes.md | every spec path marked exists/missing with file:line evidence | done |
| T-01 | qa-lead | pnoa-director | 13.4 | docs/pnoa/verify/baseline.md | collect output recorded; baseline command known | done |
| T-02 | spec-keeper | pnoa-director | 6, 19 | docs/pnoa/implementation-map.md, docs/pnoa/policy-proposals.md, ledger | map cites recon notes; proposals list variable values | done |

## Blocked / human

| Item | Needed from the human | Status |
| --- | --- | --- |
| Phase 0 gate | Approve docs/pnoa/implementation-map.md; apply docs/pnoa/policy-proposals.md (all `keep`) with `python3 scripts/agents/gen_agents.py --set VAR=value`; confirm DATA_ROOT=/home/pepe_/data/cordoba_pnoa outside /mnt | waiting |
| Phase 1 inputs (after gate) | Choose the 5-10 km Córdoba pilot route; confirm CNIG PNOA LiDAR availability/tiles; vertical datum UNCONFIRMED until geodesy-specialist verifies | waiting |

# Sprint current

Writer: pnoa-director only. Agents find their row with `grep -n "T-xx" docs/pnoa/sprint-current.md`.
Sprint branch: `pnoa/sprint-0` (created by the human). Delivered rows record `commit: <sha>`.

## Phase 0: Recon (GATE CLOSED by human, 2026-12-08)

| T-id | Owner | Lead | Spec | Files | Acceptance | Status |
| --- | --- | --- | --- | --- | --- | --- |
| T-00 | repo-scout | pnoa-director | 6 | docs/pnoa/recon/recon-notes.md | every spec path marked exists/missing with file:line evidence | done |
| T-01 | qa-lead | pnoa-director | 13.4 | docs/pnoa/verify/baseline.md | collect output recorded; baseline command known | done |
| T-02 | spec-keeper | pnoa-director | 6, 19 | docs/pnoa/implementation-map.md, docs/pnoa/policy-proposals.md, ledger | map cites recon notes; proposals list variable values | done |

Gate decisions (human, 2026-12-08): implementation-map.md approved. Pilot route accepted as pilot exception (<5 km): "SS 4+7 Espiel, Rally Sierra Morena 2026", 4.82 km (N-502a/N-432A), ACR scenario `espiel_ss4`, EPSG:25830; geometry source GPX export Rally-Maps.com (RallyToGPX). DATA_ROOT target `~/data/cordoba_pnoa` (both machines). Recorded in ledger D-0026, D-0027.

## Blocked / human

| Item | Needed from the human | Status |
| --- | --- | --- |
| Apply DATA_ROOT in policy | Run `python3 scripts/agents/gen_agents.py --set DATA_ROOT=~/data/cordoba_pnoa` then `python3 scripts/agents/gen_agents.py` (human-only: policy.json/gen_agents). I cannot run gen_agents.py (not in my allowed commands). | waiting |
| Configure runner.env | Create `scripts/agents/runner.env` with `PNOA_DATA_ROOT=~/data/cordoba_pnoa` outside /mnt (gitignored, human-only). | waiting |
| Phase 1 data | Download CNIG PNOA LiDAR tiles for the pilot route + buffer; provide tile IDs/manifest. Vertical datum UNCONFIRMED until geodesy-specialist verifies (blocks production use, D-0013). | waiting |

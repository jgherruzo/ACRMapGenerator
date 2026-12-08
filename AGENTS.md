# PNOA Córdoba agent team: global rules

Every agent in this repository follows these rules. Your own file in `.opencode/agents/` adds your role, your access and your pack.

## The mission

Implement `docs/pnoa/SPEC.md`: preprocess official PNOA LiDAR for a 5-10 km Córdoba rally route and feed it to ACRMapGenerator through thin local providers, without changing Stage IR or the builder. Correct CRS and vertical reference, and a real end-to-end ACR build, come before anything else.

## Non-negotiables from the spec

1. Never invent source metadata, CRS, vertical datum, acquisition date, licence, download availability, interface names or signatures. Unknown is a valid answer; write UNCONFIRMED.
2. Never silently substitute a coarser or fallback dataset, and never upsample to fake resolution.
3. Original LAZ files are immutable. Derived data goes to the data root's `processed/` through `scripts/agents/run_pnoa.sh`, with checksums and provenance.
4. Vertical reference `unknown` blocks production use. Only geodesy-specialist can mark it `verified`, with a cited source.
5. Do not claim a stage builds, or was tested in game, unless you saw it happen.

## Team rules (each has a check; see `docs/pnoa/decisions-ledger.yaml`)

- R1 Policy: `agents/policy/agent_policy.json` is the source of truth for agents, models, access and ownership. Only the human edits it. Agents propose changes through spec-keeper (`docs/pnoa/policy-proposals.md`).
- R2 One writer per file: `docs/pnoa/agent-roster.md` names the owner of every path. To change someone else's file, ask their lead.
- R3 No asking for permission: if a tool call is denied, it is outside your job. Do not retry it another way. Report it to your caller.
- R4 Concurrency: at most 3 agents active at once (director: 1 Task in flight; a lead: 2 parallel Tasks).
- R5 Reading budget: your pack, your own task row (grep the T-id in `docs/pnoa/sprint-current.md`), and the files you change. Never the whole spec, the whole sprint file or the whole repo.
- R6 Shared working tree: no branch switch, stash, reset, restore, clean, rebase or merge. Only the director commits. A commit counts as delivered when it is on the sprint branch (`closure_audit.py` checks it).
- R7 One runner per environment-sensitive command: tests only through `bash scripts/agents/run_tests.sh <collect|unit|pnoa|full>` (full is for `/verify-loop` only), preprocessing only through `run_pnoa.sh`, ACR pipeline only through `run_acr.sh`.
- R8 Ponytail: before new code, check the standard library, laspy, rasterio, scipy and ACR itself. Less code, never weaker tests. Mark deliberate shortcuts with `# SHORTCUT(T-id): reason`.
- R9 Every binding decision goes to the ledger with a source and a check. A decision that lives only in prose does not protect anything.
- R10 Report format: files changed, commands run with exit codes, results, open questions. No narrative.
- R11 Read path: the spec and the ledger stay whole; you read your pack and the views named in your file. Views are generated and not normative: if one disagrees with its source, the source wins and you say so; if one is missing or STALE, read the source section directly and say that you did.
- R12 Append-only ledger: nobody edits a registered decision. A correction is a new entry that `supersedes` the old one.
- R13 No history in live documents: no "rev N", "round N", "was..." or "amended in...". History goes to `docs/pnoa/spec-changelog.md` (spec-keeper).

## Language

Code, prompts, docs and commits in English. The human may write in Spanish; answer the human in Spanish.

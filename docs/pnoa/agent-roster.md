<!-- GENERATED from agents/policy/agent_policy.json by scripts/agents/gen_agents.py. Do not edit; change the policy and regenerate. -->
# Agent roster and file ownership

| Agent | Group | Level | Model | Delegates to |
| --- | --- | --- | --- | --- |
| `pnoa-director` | definition | 1 | `opencode/big-pickle` | spec-keeper, repo-scout, geodesy-specialist, lidar-data-specialist, preprocess-lead, integration-lead, qa-lead, code-reviewer, documentation-writer |
| `spec-keeper` | definition | 2 | `opencode/nemotron-3.5-super-vl-free` | - |
| `repo-scout` | definition | 2 | `opencode/nemotron-3.5-super-vl-free` | - |
| `geodesy-specialist` | specialist | 2 | `opencode/iceman-free` | - |
| `lidar-data-specialist` | specialist | 2 | `opencode/nemotron-3.5-super-vl-free` | - |
| `preprocess-lead` | execution | 2 | `opencode/big-pickle` | laz-specialist, raster-specialist, test-specialist, geodesy-specialist, code-reviewer, refactoring-specialist, developer-escalation, documentation-writer |
| `integration-lead` | execution | 2 | `opencode/big-pickle` | provider-specialist, test-specialist, code-reviewer, refactoring-specialist, developer-escalation, documentation-writer |
| `qa-lead` | execution | 2 | `opencode/big-pickle` | test-specialist, validation-specialist, geodesy-specialist, code-reviewer, developer-escalation |
| `laz-specialist` | execution | 3 | `opencode/deepseek-v4.1-flash-free` | - |
| `raster-specialist` | execution | 3 | `opencode/deepseek-v4.1-flash-free` | - |
| `provider-specialist` | execution | 3 | `opencode/deepseek-v4.1-flash-free` | - |
| `test-specialist` | execution | 3 | `opencode/deepseek-v4.1-flash-free` | - |
| `validation-specialist` | execution | 3 | `opencode/mimo-v2.6-flash-free` | - |
| `code-reviewer` | cross-cutting | 3 | `opencode/iceman-free` | - |
| `documentation-writer` | cross-cutting | 3 | `opencode/nemotron-3.5-lightning-free` | - |
| `refactoring-specialist` | cross-cutting | 3 | `opencode/deepseek-v4.1-flash-free` | - |
| `developer-escalation` | cross-cutting | 3 | `opencode/big-pickle` | - |

## Ownership (one writer per artifact)

| Path | Writer |
| --- | --- |
| `docs/pnoa/sprint-current.md` | `pnoa-director` |
| `docs/pnoa/sprints/**` | `pnoa-director` |
| `docs/pnoa/decisions-ledger.yaml` | `spec-keeper` |
| `docs/pnoa/implementation-map.md` | `spec-keeper` |
| `docs/pnoa/verify-checklist.md` | `spec-keeper` |
| `docs/pnoa/policy-proposals.md` | `spec-keeper` |
| `docs/pnoa/closure/**` | `spec-keeper` |
| `docs/pnoa/spec-changelog.md` | `spec-keeper` |
| `docs/pnoa/recon/**` | `repo-scout` |
| `docs/pnoa/research/geodesy/**` | `geodesy-specialist` |
| `docs/pnoa/research/sources/**` | `lidar-data-specialist` |
| `docs/pnoa/data-acquisition.md` | `lidar-data-specialist` |
| `tools/pnoa_preprocessor/pyproject.toml` | `preprocess-lead` |
| `tools/pnoa_preprocessor/config.example.yaml` | `preprocess-lead` |
| `tools/pnoa_preprocessor/src/pnoa_preprocessor/__init__.py` | `preprocess-lead` |
| `tools/pnoa_preprocessor/src/pnoa_preprocessor/config.py` | `preprocess-lead` |
| `tools/pnoa_preprocessor/src/pnoa_preprocessor/cli.py` | `preprocess-lead` |
| `scripts/pnoa/*.py` | `preprocess-lead` |
| `.gitignore` | `integration-lead` |
| `docs/pnoa/integration/**` | `integration-lead` |
| `docs/pnoa/verify/**` | `qa-lead` |
| `tools/pnoa_preprocessor/src/pnoa_preprocessor/inspect.py` | `laz-specialist` |
| `tools/pnoa_preprocessor/src/pnoa_preprocessor/manifest.py` | `laz-specialist` |
| `tools/pnoa_preprocessor/src/pnoa_preprocessor/download.py` | `laz-specialist` |
| `tools/pnoa_preprocessor/src/pnoa_preprocessor/preprocess.py` | `laz-specialist` |
| `tools/pnoa_preprocessor/src/pnoa_preprocessor/tile_index.py` | `laz-specialist` |
| `tools/pnoa_preprocessor/src/pnoa_preprocessor/raster_io.py` | `raster-specialist` |
| `tools/pnoa_preprocessor/src/pnoa_preprocessor/dtm.py` | `raster-specialist` |
| `tools/pnoa_preprocessor/src/pnoa_preprocessor/dsm.py` | `raster-specialist` |
| `tools/pnoa_preprocessor/src/pnoa_preprocessor/canopy.py` | `raster-specialist` |
| `tools/pnoa_preprocessor/src/pnoa_preprocessor/intensity.py` | `raster-specialist` |
| `src/acr_map_generator/sources/terrain/cordoba_pnoa.py` | `provider-specialist` |
| `src/acr_map_generator/sources/canopy/cordoba_pnoa.py` | `provider-specialist` |
| `src/acr_map_generator/sources/pointcloud/cordoba_pnoa.py` | `provider-specialist` |
| `src/acr_map_generator/sources/terrain/__init__.py` | `provider-specialist` |
| `src/acr_map_generator/sources/pointcloud/__init__.py` | `provider-specialist` |
| `src/acr_map_generator/sources/canopy/__init__.py` | `provider-specialist` |
| `tests/pnoa/**` | `test-specialist` |
| `tools/pnoa_preprocessor/src/pnoa_preprocessor/validate.py` | `validation-specialist` |
| `tools/pnoa_preprocessor/src/pnoa_preprocessor/compare.py` | `validation-specialist` |
| `docs/pnoa/reports/**` | `validation-specialist` |
| `docs/pnoa/reviews/**` | `code-reviewer` |
| `scripts/pnoa/README.md` | `documentation-writer` |
| `tools/pnoa_preprocessor/README.md` | `documentation-writer` |
| `docs/pnoa/guide/**` | `documentation-writer` |

## Declared exceptions (free-role agents)

- `refactoring-specialist` may also edit: `tools/pnoa_preprocessor/src/pnoa_preprocessor/**`, `scripts/pnoa/*.py`, `src/acr_map_generator/sources/*/cordoba_pnoa.py`
- `developer-escalation` may also edit: `tools/pnoa_preprocessor/src/pnoa_preprocessor/**`, `scripts/pnoa/*.py`, `tests/pnoa/**`, `src/acr_map_generator/sources/*/cordoba_pnoa.py`

## Human-only files

- `agents/policy/**`
- `opencode.jsonc`
- `.opencode/**`
- `AGENTS.md`
- `scripts/agents/**`
- `docs/pnoa/SPEC.md`
- `docs/pnoa/agent-roster.md`
- `docs/pnoa/packs/**`
- `/home/simulador/data/cordoba_pnoa/**`
- `docs/pnoa/views/**`

## Model tiers

| Tier | Model | Fallback | Window (tokens) | Why |
| --- | --- | --- | --- | --- |
| lead | `opencode/big-pickle` | `opencode/iceman-free` | 200000 | Strongest free coding/agentic model observed; orchestration, gating and escalation. |
| review | `opencode/iceman-free` | `opencode/glm-5.3-flash-free` | 262144 | Reasoning model with 131K output; a different model from the writers so reviews are independent. |
| longctx | `opencode/nemotron-3.5-super-vl-free` | `opencode/hy4-flash-free` | 1048576 | 1M context and image input: repository recon, ledger work, reading CNIG pages and screenshots. |
| coder | `opencode/deepseek-v4.1-flash-free` | `opencode/glm-5.3-flash-free` | 200000 | Fast, strong at terminal/coding tasks; implementation specialists. |
| vision | `opencode/mimo-v2.6-flash-free` | `opencode/hy4-flash-free` | 200000 | Multimodal: reads elevation profiles, difference rasters and seam plots rendered as PNG. |
| docs | `opencode/nemotron-3.5-lightning-free` | `opencode/flint-40b-free` | 262144 | Cheap and fast; documentation and session titles. |

## Read path (who reads what, through which view)

| Artifact | Writer | Readers | How they read it |
| --- | --- | --- | --- |
| `docs/pnoa/SPEC.md` | human (sealed) | all agents | their pack (docs/pnoa/packs/<agent>.md); fallback: the named sections |
| `docs/pnoa/decisions-ledger.yaml` | spec-keeper (append-only) | spec-keeper (whole), leads, director, reviewer, geodesy | docs/pnoa/views/binding-decisions.md; specialists get decisions scoped to them in their pack |
| `docs/pnoa/sprint-current.md` | pnoa-director | all agents | grep of their own T-id row; history moves to docs/pnoa/sprints/ at close |
| `docs/pnoa/implementation-map.md` | spec-keeper | leads, provider-specialist | grep of the spec item or file they work on |
| `docs/pnoa/verify-checklist.md` | spec-keeper | qa-lead | whole (short) |
| `docs/pnoa/policy-proposals.md` | spec-keeper | human | whole |
| `docs/pnoa/spec-changelog.md` | spec-keeper | human | whole; agents never need it |
| `docs/pnoa/data-acquisition.md` | lidar-data-specialist | human | whole |

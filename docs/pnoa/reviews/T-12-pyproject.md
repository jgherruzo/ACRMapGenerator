# Review: T-12 — `tools/pnoa_preprocessor/pyproject.toml` (D-0016 / R8)

- **Task:** T-13 (review of T-12)
- **Reviewer:** code-reviewer
- **Date:** 2026-12-08
- **Scope:** `tools/pnoa_preprocessor/pyproject.toml` only (no code edited). Cross-checked against root `pyproject.toml`, D-0016 (`docs/pnoa/decisions-ledger.yaml:146-154`; view `docs/pnoa/views/binding-decisions.md:23` agrees), `docs/pnoa/implementation-map.md` Phase 2 / D-0016 refs, and ACR core source (`src/acr_map_generator/core/laz.py`, `core/copc.py`).
- **Evidence commands (read-only):** `git diff --name-only -- tools/pnoa_preprocessor/pyproject.toml pyproject.toml` (no output; root unchanged), `git status --short -- tools/pnoa_preprocessor/pyproject.toml pyproject.toml` (`?? tools/pnoa_preprocessor/pyproject.toml`), `grep -n "numpy|pyproj|lazrs|laspy" pyproject.toml`, `grep -n "laspy|lazrs" src/acr_map_generator/core/laz.py src/acr_map_generator/core/copc.py`, `grep -n "acr_map_generator" tests/conftest.py`, `ls tools/pnoa_preprocessor/src/pnoa_preprocessor/`.

## Verdict: PASS

No blocking findings. D-0016 isolation intent is satisfied by the inspected file; residual risks are non-blocking and noted below.

## Findings

### 1. ACR dependency + editable source path — OK (non-blocking note)
- `tools/pnoa_preprocessor/pyproject.toml:7` declares `"acr-map-generator"` as a runtime dependency.
- `tools/pnoa_preprocessor/pyproject.toml:12-13` declares `[tool.uv.sources] acr-map-generator = { path = "../..", editable = true }`.
- Relative path is correct: from `tools/pnoa_preprocessor/` to repo root is `../..`; root project name is `acr-map-generator` (`pyproject.toml:2`). This reuses the ACR runtime rather than duplicating it (R8 / ponytail).
- **Severity:** non-blocking (informational). **Note:** the dependency carries no version constraint; the local path source makes this moot for this isolated project, but it also means resolution is entirely path-driven (acceptable given the declared isolation model).

### 2. Only ACR-missing deps remain; numpy/pyproj removal justified; lazrs transitivity — OK with non-blocking caveat
- Preprocessor runtime deps are only `acr-map-generator`, `laspy`, `pyyaml` (`tools/pnoa_preprocessor/pyproject.toml:6-10`). `numpy` and `pyproj` are not declared.
- ACR root declares `numpy>=2.5.4` (`pyproject.toml:20`) and `pyproj>=3.8.0` (`pyproject.toml:23`), so removing them from the preprocessor avoids duplication and is consistent with R8.
- ACR root declares `lazrs>=0.9.0` (`pyproject.toml:18`) and ACR core imports it directly (`src/acr_map_generator/core/laz.py:13,61`; `src/acr_map_generator/core/copc.py:22,210`). Therefore `lazrs` is present transitively when `acr-map-generator` is installed.
- **LAZ decoding consequence:** `laspy` is declared without a backend extra (`laspy`, not `laspy[lazrs]`). For compressed PNOA `.laz` files, laspy needs a LAZ backend; because `acr-map-generator` pulls `lazrs` transitively, LAZ decoding should work in the intended environment. However this is an *implicit* coupling to ACR's dependency set.
- **Severity:** non-blocking. **Recommendation:** consider `laspy[lazrs]` (or an explicit `lazrs` dep) to make the LAZ backend requirement explicit and resilient to future ACR dep changes; not required for D-0016 compliance since ACR currently provides `lazrs` and duplicating it would cut against R8. Also note `laspy`/`pyyaml` have no version constraints (SPEC §8 asks to pin/constrain tested versions) — non-blocking hygiene, not a D-0016 violation.

### 3. Dev pytest lower bound + ACR env need — OK
- `tools/pnoa_preprocessor/pyproject.toml:18` declares `pytest>=9.2.0`, matching root (`pyproject.toml:53`).
- `tests/conftest.py:13` imports `acr_map_generator`, so the ACR package/environment is required for the test suite; declaring `acr-map-generator` as a dependency of the preprocessor project is coherent with that need.
- **Severity:** non-blocking (informational).

### 4. `uv_build` backend + module auto-discovery — OK, residual risk noted
- `tools/pnoa_preprocessor/pyproject.toml:22-23` uses `requires = ["uv_build>=0.12.17,<0.13.0"]` / `build-backend = "uv_build"`, matching root (`pyproject.toml:48-49`).
- Package layout exists at `tools/pnoa_preprocessor/src/pnoa_preprocessor/{__init__,cli,config}.py`, which matches the same `src/<package>` convention the root uses (`src/acr_map_generator`).
- **Residual risk (flagged per task):** `uv_build` auto-discovery is convention-based; this repo relies on the same convention at root, so risk is low, but it is not explicitly pinned via `[tool.uv.build-backend]` module/name settings. If discovery ever fails, the symptom would be an install/build error (loud), not silent wrong behavior.
- **Severity:** non-blocking.

### 5. D-0016 isolation preserved (core runtime unchanged) — OK
- Root `pyproject.toml:17-28` runtime deps remain `lazrs, matplotlib, numpy, platformdirs, pydantic, pyproj, rasterio, requests, scipy, tzdata` — no PDAL/GDAL and no preprocessing-only dep added. `git diff --name-only -- pyproject.toml` is empty.
- The new preprocessing-only deps (`laspy`, `pyyaml`) live only in `tools/pnoa_preprocessor/pyproject.toml`, not in root.
- **Severity:** non-blocking (informational / pass).

### 6. `[tool.uv.sources]` scope / root lock-venv risk — low, inferred (not executed)
- The `[tool.uv.sources]` table is defined only in `tools/pnoa_preprocessor/pyproject.toml:12-13` (the preprocessor project). Root `pyproject.toml` contains no `[tool.uv.sources]` and no `[tool.uv.workspace]`/workspace membership referencing `tools/pnoa_preprocessor`.
- Inference (no `uv` run, per constraints): this source override applies to the preprocessor project's dependency resolution, not to the root project. It should not alter the root lock/venv by itself; root resolution would only be affected if root were made a uv workspace that included this member or if someone ran uv against root with this project wired in.
- **Severity:** non-blocking. **Caveat:** cannot be proven without running `uv` (denied); treat as a reasoned inference, not a runtime confirmation.

## Blocking findings

None.

## One-line conclusion

PASS — `tools/pnoa_preprocessor/pyproject.toml` satisfies D-0016 (editable ACR path dep `../..`, only `laspy`+`pyyaml` added, root deps unchanged, uv_build matches root); only non-blocking risks remain (implicit `lazrs` via ACR, uv_build convention-based discovery, unversioned laspy/pyyaml, uv-scope inferred without execution).

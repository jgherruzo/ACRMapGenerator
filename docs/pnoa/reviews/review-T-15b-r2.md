# Review T-15b r2: re-review after patches

Verdict: **CHANGES** (1 blocking code finding, 1 external blocker outside agent control)

Reviewed diff (uncommitted working tree): `tools/pnoa_preprocessor/src/pnoa_preprocessor/compare.py`,
`tools/pnoa_preprocessor/src/pnoa_preprocessor/cli.py`, `tests/pnoa/test_compare.py`, plus the
untracked `tools/pnoa_preprocessor/src/pnoa_preprocessor/seams.py`, `scripts/pnoa/seams.py`,
`tests/pnoa/test_seams.py`. Prior review: `docs/pnoa/reviews/review-T-15b.md`.

## Status of the r1 findings

| r1 | Finding | Status |
|----|---------|--------|
| 1 | `run_pnoa.sh` lacks `seams` | **OPEN (external, human-only)** |
| 2 | `--worst` silently capped at 100 | **PARTIAL** (counts recorded, cap still silent) |
| 3 | `reference` shape unstable | **PARTIAL** (`references` stable now, `reference` still polymorphic) |
| 4 | Vertical reference absent from report | **NOT RESOLVED** (key added, but it invents a shared status) |
| 5 | No tile-boundary seam test | **RESOLVED** (`tests/pnoa/test_seams.py:105-130`) |
| 6 | Ponytail: 5x path normalization, hand-rolled gradient | **PARTIAL** (`np.gradient` landed; parse still flattens 3x) |
| 7 | Mosaic overlap priority undocumented | **OPEN** |
| 8 | Seam threshold hardcoded/absent, verdict silent | **OPEN** |
| 9 | Tile boundary assumed at index multiples | **OPEN** (new test entrenches the assumption) |
| 10 | Missing `--worst 0`/negative tests, mosaic paths | **PARTIAL** (tests added; per-reference paths still unasserted) |

## Blocking

1. `compare.py:455` - `vertical_reference` now exists, but it assigns the **same** value to the DTM
   and to the reference raster, taken from `config.dataset.vertical_reference_status`:
   - The DTM's known status is `verified` (sidecar, D-0032/D-0040), while `config.local.yaml:10`
     says `verify`; the report would contradict the DTM sidecar it is meant to describe.
   - The reference raster (CNIG MDT02 orthometric, or Copernicus at the corridor edge) has no
     vertical metadata read from the file here. Copying the PNOA dataset status onto it invents
     metadata, which is a spec non-negotiable (SPEC 3.2/4.2, D-0013).
   - Fix: report the DTM status from its sidecar/config as actually known, and the reference
     status as `UNCONFIRMED` unless read from the file or passed explicitly (e.g. a new
     `--reference-vertical` option with a cited source). Add the vertical-reference caveat to
     `known_limitations` (`compare.py:463-466`).
   - Consequence: `_UNCONFIRMED` (`compare.py:12`) is now unused, and no test covers the key.

## External blocker (report only, not fixable by any agent)

2. `scripts/agents/run_pnoa.sh:14` - `seams` is still missing from `SUBCOMMANDS`, so
   `bash scripts/agents/run_pnoa.sh seams ...` exits 2. `agent_policy.json` lists
   `scripts/agents/**` under `edit_always_deny`, so no agent can patch it; the human owns it.
   Until then the T-15b requirement "Run on real data" for `seams` cannot be satisfied through
   the sanctioned runner (`scripts/pnoa/seams.py` alone is not runnable by agents).

## Non-blocking changes

3. `compare.py:444` - `worst_json = worst[:100]` still truncates silently. The counts
   `worst_points_requested`/`worst_points_returned` (`:451-452`) now make it observable, so this
   is much better, but the cap is still absent from `known_limitations` and nothing is printed to
   stderr. Either honour N or document the 100-point cap. `compare.py:291` also still sorts every
   valid cell (`argsort`) instead of `np.argpartition`.
4. `compare.py:426` - `reference` is still a dict for one raster and a list for several under the
   unchanged `pnoa_compare_v1` format; the new `references` list (`:454`) and `reference_count`
   (`:453`) are stable, so document that consumers should use `references`, or make `reference`
   always a list.
5. `compare.py:213-216` - mosaic overlaps still resolve first-listed-wins with no note in the
   usage (`compare.py:16-22`) or `known_limitations`; `ref_nodata` is also taken from the first
   reference only, which is wrong if tiles use different NoData values.
6. Ponytail - reference path flattening is still repeated three times in `_parse_args`
   (`compare.py:56-67`, `:84-89`, `:114-122`) even though `_normalize_ref_paths` (`:25-37`)
   exists; one normalization after parsing is enough. The `np.gradient` change (`:233-249`) is
   resolved.
7. `seams.py:162` - the `0.5` m verdict threshold is still hardcoded and absent from the report,
   and "seam detected" still exits 0 with nothing on stderr. `seams.py:136` still assumes tile
   boundaries are at index multiples of `tile_size_m / px`; the new test (`test_seams.py:105-130`)
   now locks that assumption in without stating it in the report.
8. `tests/pnoa/test_compare.py:333-334` - the mosaic test asserts `reference` is a 2-element list
   but not that the paths are `reference_left.tif` / `reference_right.tif` (nor the
   `references[i]["path"]` values); a reference-order or duplication regression would pass.
9. Nits: `_dtm_slope` (`compare.py:236-248`) zero-fills NoData before the gradient, so slope in
   valid cells adjacent to a hole is distorted; the later mask only clears the hole cells.
   `seams.py:134` unpacks `height, width` and never uses them.

## Commands run

- `bash scripts/agents/run_tests.sh unit -k "compare or seams"` -> exit 0,
  `10 passed, 118 deselected in 3.82s`.
- `bash scripts/agents/run_tests.sh unit` -> exit 0, `128 passed in 6.44s` (full `tests/pnoa`
  unit set, no collection errors).
- `git diff` / `git show HEAD:...` / file reads only. `run_pnoa.sh` was not executed: no data
  root access in this role, and `seams` is not accepted by the runner (item 2).

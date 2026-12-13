# Review T-15b r3: final review after all patches

Verdict: **APPROVE** (no blocking code findings; 1 external human-only blocker noted; non-blocking notes below)

Reviewed working tree: `tools/pnoa_preprocessor/src/pnoa_preprocessor/compare.py`,
`tools/pnoa_preprocessor/src/pnoa_preprocessor/seams.py`,
`tools/pnoa_preprocessor/src/pnoa_preprocessor/cli.py`, `scripts/pnoa/seams.py`,
`tests/pnoa/test_compare.py`, `tests/pnoa/test_seams.py`.
Prior reviews: `review-T-15b.md` (r1), `review-T-15b-r2.md` (r2).

## Blocking findings from r1/r2

| # | Finding | Status |
|---|---------|--------|
| r2-1 | `vertical_reference` assigned one shared status to DTM and reference, taken from config | **RESOLVED** (conservative form) |
| r1-1 / r2-2 | `run_pnoa.sh` lacks `seams` | **OPEN, external (human-only)** |

r2-1: `compare.py:456` now reports `{"dtm": "UNCONFIRMED", "reference": "UNCONFIRMED"}`.
No status is copied from the PNOA dataset onto the reference raster, so no metadata is
invented (SPEC 3.2/4.2, D-0013); `UNCONFIRMED` is the spec-sanctioned answer when the
value is not read from the file. `_UNCONFIRMED` (`compare.py:12`) is used again. The DTM
sidecar status is still not surfaced (see note 1), which is informational, not a
correctness risk: the report can only understate, never overstate, vertical confidence.

r1-1 / r2-2: `scripts/agents/run_pnoa.sh:14` still lists
`inspect manifest preprocess dtm dsm canopy intensity index validate compare fixtures`
without `seams`, so `bash scripts/agents/run_pnoa.sh seams ...` exits 2 with usage.
`scripts/agents/**` is human-owned (`edit_always_deny`), so no agent can patch it.
Untracked `seam_report.json` shows a real-data run happened, but not through the
sanctioned runner. Human action required; not a code finding.

## Patch check (the items named in the task)

- **vertical_reference UNCONFIRMED**: present (`compare.py:456`); see note 1.
- **p95**: added as `np.percentile(np.abs(diff_arr), 95)` (`compare.py:435`); not asserted by any test (note 7).
- **counts/truncated**: `worst_points_requested` / `worst_points_returned` (`compare.py:452-453`)
  and `worst_points_truncated` (`compare.py:464`); the 100-point cap itself remains (`compare.py:445`, note 2).
- **np.gradient**: `_dtm_slope` now uses `np.gradient(filled, py, px)` (`compare.py:245`); r2 note resolved.
- **tests**: worst-points present/sorted/finite-slope, `--worst 0`, `--worst -1`, mosaic,
  and the 1000-cell tile-boundary seam test all exist and pass.

## Non-blocking notes

1. `compare.py:456` - both statuses are `UNCONFIRMED`. The DTM's status is actually known
   from its sidecar (`dtm.tif.json`: `vertical_reference_status: verified`, D-0032/D-0040).
   Consider reading the sidecar when present (`Path(str(dtm_path) + ".json")`), keeping the
   reference `UNCONFIRMED`, and adding a vertical-reference line to `known_limitations`
   (`compare.py:465-468`). No test asserts the key.
2. `compare.py:445` - `worst[:100]` still caps `--worst N`; the truncation is now observable
   (`:464`) but is not documented in the usage (`:16-22`) or `known_limitations`, and
   `worst_point_diffs` has already computed all N points. Either honour N or document the
   cap. `compare.py:291` still sorts every valid cell (`argsort`) instead of `argpartition`.
3. `compare.py:426` - `reference` is a dict for one raster and a list for several under the
   unchanged `pnoa_compare_v1` format. `references` (`:455`) and `reference_count` (`:454`)
   are stable; document that consumers must use `references`, or make `reference` a list.
4. `compare.py:213-216` - mosaic overlaps still resolve first-listed-wins, undocumented,
   and `ref_nodata` comes from the first reference only (wrong if tiles differ). The two
   MDT02 tiles in the real run do not overlap, so no impact today.
5. `compare.py:25-37`, `:56-67`, `:84-89`, `:114-122`, `:412` - reference-path
   normalization is still repeated at every layer; the comma/space flattening also splits a
   path that contains a space (regression vs. `Path(item).expanduser()`). Normalize once
   after parsing and split only on commas.
6. `seams.py:162` - the `0.5` m verdict threshold is hardcoded and absent from the report;
   a `seam detected` verdict still exits 0 with nothing on stderr. The real-data report
   (`seam_report.json`) flags a seam at max row jump 2.34 m and tile row 1.84 m (means
   ~0.16 m); with a max-jump rule on natural terrain this over-flags, so the numbers, not
   the verdict, are the evidence. Record the threshold and consider a mean- or
   slope-normalized rule. `seams.py:134` (`height, width`) is unused; `seams.py:136`
   assumes tile boundaries at index multiples (true here: origin 322000/4227000, 1 m).
7. Tests: no assertion of `p95`, `vertical_reference`, the 100-point cap/`worst_points_truncated`,
   or the mosaic reference paths (`tests/pnoa/test_compare.py:333-334` asserts only the list
   length); `test_seams.py` lacks invalid-argument and missing-DTM cases.
8. Untracked `comparison_report_union.json` and `seam_report.json` sit in the repository
   root. Do not commit them; if an agent produced them, derived outputs belong under the
   data root's `processed/` (SPEC 3.2/16).
9. `compare.py` - `_align_reference` is recomputed four times per run (run, sample, edge,
   worst). Pass the aligned arrays through instead (SPEC 16, avoid duplicate processing).

## Real-data evidence (untracked files, read only)

- `comparison_report_union.json`: 2 MDT02 references, 9,000,000 valid pixels, bias +0.306 m,
  RMSE 0.370 m, p95 0.609 m, max 7.87 m, corridor-edge offset +0.333 m over 583,928 px,
  worst 10/10, `vertical_reference` both `UNCONFIRMED`.
- `seam_report.json`: 3000x3000 1 m DTM, verdict `seam detected`, max row 2.335 m, max
  tile row 1.839 m, mean jumps ~0.16 m.

## Commands run

- `bash scripts/agents/run_tests.sh unit` -> exit 0, `128 passed in 6.83s`.
- `bash scripts/agents/run_tests.sh unit -k "compare or seams"` -> exit 0,
  `10 passed, 118 deselected in 3.63s`.
- `git diff` / `git status` / `git log` and file reads only. `run_pnoa.sh` was not executed:
  no data root access in this role, and `seams` is not accepted by the runner.

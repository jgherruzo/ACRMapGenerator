# Review T-15b: compare.py multi-reference + --worst, seams.py, cli registration

> Superseded for re-review by `docs/pnoa/reviews/review-T-15b-r2.md` (after patches).

Verdict: **CHANGES**

Reviewed diff: `tools/pnoa_preprocessor/src/pnoa_preprocessor/compare.py`,
`tools/pnoa_preprocessor/src/pnoa_preprocessor/cli.py`,
`tests/pnoa/test_compare.py`, plus new `tools/pnoa_preprocessor/src/pnoa_preprocessor/seams.py`,
`scripts/pnoa/seams.py`, `tests/pnoa/test_seams.py`.

## Checklist

1. Spec non-negotiables (SPEC 3.2, 4.2, 16, 20): **partial**
   - Inputs are opened read-only; outputs go to `processed/metadata/` under the root. Pass.
   - No invented metadata, CRS, datum or licence: the seam report only records facts read from the
     file/CLI. Pass.
   - No silent fallback or upsampling: no source substitution. But mosaic overlap resolves
     silently (first reference wins) and `--worst` is silently capped (items 2 and 7). Fail.
   - Vertical reference is not handled at all in the comparison report (item 4). Fail.
2. Interfaces (ACR contracts, Stage IR): not touched. CLI registration is correct:
   `seams` is in `SUBCOMMANDS` and `_IMPLEMENTED` and dispatched (`cli.py:33,36,152-155`),
   and the thin wrapper matches the existing `scripts/pnoa/compare.py` pattern. The
   `pnoa_compare_v1` report schema changes shape for `reference` (item 3).
3. Tests: **partial**. They exist, are offline (synthetic GeoTIFFs under `tmp_path`, no network,
   `importorskip` for rasterio/pnoa_preprocessor) and can fail. Gaps in items 5 and 10.
4. Ponytail: **fail** (item 6).
5. Errors and logs: mostly pass. Actionable messages for missing DTM/reference, non-zero exit on
   parse and runtime errors, warnings distinguished from failures. Minor points in items 8 and 9.

## Changes

1. `scripts/agents/run_pnoa.sh:14` - `seams` is missing from `SUBCOMMANDS`, so
   `bash scripts/agents/run_pnoa.sh seams ...` exits 2 with usage (`:16`). The subcommand cannot be
   run through the only sanctioned runner, so "Run on real data" for seams cannot happen.
   Add `seams` to the list (the T-15b row assigns this file).
2. `compare.py:458` - `worst_json = worst[:100]` silently truncates `--worst N` to 100, and the
   report has no `worst_requested`/`worst_returned` count. The task says "save N worst points".
   Honour N (it is already computed), and if a cap is kept, record both counts and warn. Sort only
   the needed N (`np.argpartition`) instead of materializing all N dicts.
3. `compare.py:440` - `reference` is a dict for one reference and a list for several, under the
   unchanged `pnoa_compare_v1` format (`compare.py:13`). Consumers cannot rely on one schema.
   Keep a stable shape (e.g. always a list, or add `references` and keep `reference` as the first)
   and record `reference_count`.
4. `compare.py:142-170, 472-475` - the report never records the vertical reference of the DTM or
   the reference raster(s); `known_limitations` does not mention it either. This tool feeds the
   T-15 Z benchmark (SPEC 4.2, D-0013): a reference with a different vertical datum would produce
   a misleading offset with no warning. Emit the vertical reference status actually known, or
   `UNCONFIRMED`, for each raster; do not assume.
5. `tests/pnoa/test_seams.py:70-95` - only the 512-cell window boundary is tested with a real
   jump. `seams.py:141-142` (tile boundaries) is exercised only with zero jumps, so a regression
   in tile-boundary detection would pass. Add a test with a jump exactly on a tile boundary
   (e.g. `--tile-size-m 100` on the 10 m raster, jump at row 10).
6. Ponytail - `compare.py:25-37, 56-67, 84-91, 98-103, 114-122` normalizes reference paths in five
   places (the same flattening is repeated again at `:178-180`); one normalization after parsing is
   enough. `_dtm_slope` (`compare.py:233-263`) reimplements `np.gradient` by hand; use
   `np.gradient(filled, py, px)` and mask afterwards.
7. `compare.py:213` - on overlapping references the first listed silently wins. Document the
   priority in the usage or `known_limitations`, or reject overlaps.
8. `seams.py:162` - the `0.5` m verdict threshold is hardcoded and absent from the report. Record
   the threshold used, and note that a "seam detected" verdict still exits 0 with nothing on
   stderr; a caller can miss it.
9. `seams.py:135-136` - tile boundaries are assumed to be at index multiples of
   `tile_size_m / px`. That holds for the current DTM (origin 322000/4227000, 1 m) but not in
   general; derive the offsets from `transform.c/f` modulo `tile_size_m`, or state the assumption.
10. `tests/pnoa/test_compare.py` - no test for `--worst 0` (default, empty list) or negative
    `--worst` (rc 2), and the mosaic test does not assert the per-reference paths
    (`:290-291`).

## Commands run

- `bash scripts/agents/run_tests.sh unit -k "compare or seams"` -> exit 0,
  7 passed, 118 deselected (3.41 s). Covers `test_compare.py`, `test_seams.py` and the compare
  method test in `test_dtm.py`.
- `run_tests.sh pnoa` is outside this reviewer's access; `unit` runs `tests/pnoa` excluding
  integration/slow, which is sufficient for this diff.

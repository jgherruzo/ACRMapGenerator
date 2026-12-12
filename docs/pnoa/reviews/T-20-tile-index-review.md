# T-20 tile index review

- Task: T-20 (preprocess-lead) — raw LAZ tile index (SPEC 9.7 / D-0012, D-0014, D-0031-D-0033)
- Verdict: CHANGES
- Scope reviewed: `tools/pnoa_preprocessor/src/pnoa_preprocessor/tile_index.py`, `tests/pnoa/test_tile_index.py`, `tools/pnoa_preprocessor/src/pnoa_preprocessor/cli.py`, `scripts/pnoa/index.py` (read-only reference: `inspect.py`). No code edited.
- Evidence (reported by lead, not re-run by reviewer): `bash scripts/agents/run_pnoa.sh index --header-only --route pilot/espiel_ss4.route.geojson --route-crs EPSG:4326 --tile-buffer-m 100` exit 0 (9 tiles, 79,643,751 points, EPSG:25830 header, covered true, union matches D-0031); `bash scripts/agents/run_tests.sh pnoa` exit 0 (29 passed).

## Findings (numbered)

1. **[blocking] `bounds_crs` falls back to configured EPSG when source CRS is unknown** — `tile_index.py:196-198,321`. When `crs_string == "UNCONFIRMED"`, `bounds_crs` is set to `horizontal_crs` (config, default `"EPSG:25830"`). This labels bounds with an assumed CRS while the source CRS is unknown, which conflicts with D-0014 / SPEC 4.2 ("never assume/never guess CRS"). The record does expose `source_crs: UNCONFIRMED`, but `bounds_crs` itself is misleading/wrong for that case. Fix: when source CRS is UNCONFIRMED, set `bounds_crs` to `"UNCONFIRMED"` (or the same unknown marker) and do not default to EPSG:25830. Add a test asserting `source_crs==UNCONFIRMED => bounds_crs==UNCONFIRMED`.

2. **[non-blocking] `intersects_route_buffer` field is only present when `--route` is supplied** — `tile_index.py:293-305,382-405`. Without `--route`, per-tile records lack `intersects_route_buffer` while the schema otherwise looks the same. This is a small schema inconsistency for downstream consumers. Consider always emitting the field (`null`/omitted by documented rule) or documenting the conditional field.

3. **[non-blocking] Per-tile errors still emit a JSON index (exit 1)** — `tile_index.py:378-420`. Partial-failure behavior is explicit (errors collected, stderr named, exit 1), which is acceptable; but consumers must treat exit!=0 as non-usable. Consider documenting this in the CLI help/docstring so it is not mistaken for a valid index.

4. **[non-blocking] `tile_buffer_m` not validated as non-negative** — `tile_index.py:91-93,324-327`. Negative buffer would silently invert the selection semantics. Minor; validate `>= 0` and reject with exit 2.

## Checks

- D-0012 immutability/no copy: PASS. Tiles opened read-only (`laspy.open`); only point access is chunked classification histogram. No LAZ write/copy/rename/delete. Only file write is the optional JSON `--out` (`tile_index.py:410-417`). Checksums are reference lookups from a SHA256SUMS file (`_load_checksums`/`_lookup_checksum`), no hashing of LAZ content.
- D-0014 no silent fallback / unknown CRS: PASS with finding 1. Missing CRS decodes to `UNCONFIRMED` (`inspect._decode_crs` reused); aggregate records `missing_or_unknown`. Route coverage refuses missing/inconsistent CRS via `inspect._route_coverage` and returns exit 2 (`tile_index.py:393-401`); test covers this (`test_route_with_missing_crs_exits_2`).
- SPEC 9.7 fields: PASS. Record contains tile id, relative path, bounds + bounds CRS label, source CRS, point count, class histogram (or `null` when unavailable/header-only), acquisition/source metadata, checksum sha256 ref, vertical reference status. Route+buffer intersection selection supported (`intersects_route_buffer`, `intersecting_tile_ids`, intersecting tile count/coverage).
- Determinism: PASS. Tiles discovered via sorted `inspect._iter_tiles`; stable `tile_id=path.stem`; class histogram sorted; CRS lists sorted; JSON emitted with `sort_keys=True, indent=2`.
- `--header-only`: PASS. Skips chunk histogram read (`tile_index.py:203-206`); header facts retained; test confirms.
- No new deps: PASS. stdlib + `laspy` + intra-package `inspect` only.
- Tests: PASS (synthetic, tmp_path, no network). Cover single tile, ordering/union, checksum parse/missing file, route intersect/gap, header-only, missing CRS + route exit 2, `--out` matches stdout.

## Blocking issues

- Yes: finding 1 (unknown CRS must not be relabeled as EPSG:25830 in `bounds_crs`).

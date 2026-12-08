# Verify checklist

Writer: spec-keeper. Used by qa-lead in `/verify-loop`. Every item cites a spec section or ledger id. Evidence = command + exit code or file:line.

## Always

- [ ] V-01 `bash scripts/agents/run_tests.sh full` passes; counts recorded (SPEC 13.4, D-0007)
- [ ] V-02 `python3 scripts/agents/check_policy.py` has 0 errors (D-0003, D-0004)
- [ ] V-03 No change to Stage IR schema or builder files (`git diff --stat` on their paths is empty) (SPEC 1.5, 10.5)
- [ ] V-04 Existing provider selection unchanged: regression test for a non-Spanish route passes (SPEC 10.4, 13.4)

## Preprocessing rows

- [ ] V-10 Raw inputs unchanged: checksums match `raw/SHA256SUMS` and the manifest (SPEC 9.3, D-0012)
- [ ] V-11 Every output has CRS, transform, resolution, NoData, vertical reference and sources in its metadata (SPEC 5.2)
- [ ] V-12 Resolution claims justified by point support; no upsampling (SPEC 5, 9.4)
- [ ] V-13 `run_pnoa.sh validate` exits 0; warnings listed (SPEC 9.8)
- [ ] V-14 Vertical reference status equals the geodesy ADR; `unknown` blocks production mode (SPEC 4.2, D-0013)
- [ ] V-15 No output derived from a fallback source without a manifest entry (SPEC 3.1, D-0014)

## Provider rows

- [ ] V-20 Providers return the exact types quoted in the implementation map (SPEC 10.1-10.3)
- [ ] V-21 Coverage reported only where prepared data exist; canopy unavailable when no product (SPEC 10.2, 10.4)
- [ ] V-22 No duplicate points at tile edges (test name recorded) (SPEC 10.3, 13.1)

## End-to-end

- [ ] V-30 Stage build observed to succeed through ACR (command, exit code, artefact path) (SPEC 14.9)
- [ ] V-31 Comparison report exists with profiles, cross-sections, difference raster, seams (SPEC 15)

---
description: Phase 1 - pilot route, PNOA tiles, metadata and vertical reference
agent: pnoa-director
---
Run Phase 1 of docs/pnoa/SPEC.md. The pilot route file is: $ARGUMENTS

1. Task lidar-data-specialist: tiles intersecting route + buffer, coverage, and docs/pnoa/data-acquisition.md (manual CNIG download procedure).
2. Stop and ask the human to download the listed tiles into the data root `raw/laz/` and run `bash scripts/agents/setup_data_root.sh --freeze-raw`.
3. Task lidar-data-specialist: run the inspect runner on the raw tiles and write the inspection summary.
4. Task geodesy-specialist: ADR on horizontal CRS and vertical reference.
5. Task spec-keeper: ledger entries for tile set, coverage, CRS, vertical reference status, chosen target resolution policy.
6. Gate: report to the human whether Phase 2 can start, and under which vertical reference status.

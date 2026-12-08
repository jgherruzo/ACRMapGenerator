# Spec changelog

Writer: spec-keeper. One line per change to a live document: date | file | what | why.
Agents never need to read this file.

2026-12-08 | docs/pnoa/decisions-ledger.yaml | Appended D-0026 (pilot route "SS 4+7 Espiel, Rally Sierra Morena 2026", 4.82 km <5 km pilot exception, EPSG:25830, vertical datum UNCONFIRMED) and D-0027 (DATA_ROOT := ~/data/cordoba_pnoa) | Human gate decision 2026-12-08, Phase 0 closure
2026-12-08 | docs/pnoa/policy-proposals.md | DATA_ROOT proposed value := ~/data/cordoba_pnoa; implementation-map gate approval noted | Human instruction (works on both machines) + run_pnoa.sh /mnt constraint
2026-12-08 | docs/pnoa/decisions-ledger.yaml | Corrected D-0026 and D-0027: status active -> pending_check with specific pending_task fields (Phase 1 route validation task for D-0026; human runner.env application + verification task for D-0027) | Fix E_LEDGER errors reported by check_policy.py; entries not yet committed, corrected in place per director
2026-12-08 | docs/pnoa/decisions-ledger.yaml | Appended D-0028 (Phase 1/Phase 2 reordering: tools/pnoa_preprocessor skeleton + inspect.py + tests/pnoa/** pulled ahead of run_pnoa.sh inspect and the Phase 1 gate; check pending, pending_task names the sprint-order check) | Human approval 2026-12-08, T-11
2026-12-08 | docs/pnoa/implementation-map.md | Added D-0028 ordering note after the Phase 1 table | D-0028 ledger entry


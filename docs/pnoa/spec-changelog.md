# Spec changelog

Writer: spec-keeper. One line per change to a live document: date | file | what | why.
Agents never need to read this file.

2026-12-08 | docs/pnoa/decisions-ledger.yaml | Appended D-0026 (pilot route "SS 4+7 Espiel, Rally Sierra Morena 2026", 4.82 km <5 km pilot exception, EPSG:25830, vertical datum UNCONFIRMED) and D-0027 (DATA_ROOT := ~/data/cordoba_pnoa) | Human gate decision 2026-12-08, Phase 0 closure
2026-12-08 | docs/pnoa/policy-proposals.md | DATA_ROOT proposed value := ~/data/cordoba_pnoa; implementation-map gate approval noted | Human instruction (works on both machines) + run_pnoa.sh /mnt constraint
2026-12-08 | docs/pnoa/decisions-ledger.yaml | Corrected D-0026 and D-0027: status active -> pending_check with specific pending_task fields (Phase 1 route validation task for D-0026; human runner.env application + verification task for D-0027) | Fix E_LEDGER errors reported by check_policy.py; entries not yet committed, corrected in place per director
2026-12-08 | docs/pnoa/decisions-ledger.yaml | Appended D-0028 (Phase 1/Phase 2 reordering: tools/pnoa_preprocessor skeleton + inspect.py + tests/pnoa/** pulled ahead of run_pnoa.sh inspect and the Phase 1 gate; check pending, pending_task names the sprint-order check) | Human approval 2026-12-08, T-11
2026-12-08 | docs/pnoa/implementation-map.md | Added D-0028 ordering note after the Phase 1 table | D-0028 ledger entry
2026-12-10 | docs/pnoa/decisions-ledger.yaml | Appended D-0031 (source tile set: 9 NPC02 tiles, 79,643,751 points), D-0032 (CRS EPSG:25830 header-confirmed; vertical orthometric EGM2008-REDNAP verified, benchmark pending SPEC 15), D-0033 (route coverage covered=true gaps 0), D-0034 (target resolutions DTM 0.5/1.0 m, canopy 1.0 m, intensity 0.5 m), D-0035 (completes D-0026) | T-10
2026-12-10 | docs/pnoa/implementation-map.md | Phase 1 evidence updated: tile IDs, CRS and vertical datum confirmed; UNCONFIRMED narrowed to acquisition date and licence | T-10
2026-12-10 | docs/pnoa/implementation-map.md, docs/pnoa/decisions-ledger.yaml | Added v0.7.0 impact mapping (merge 712fbcc): no GridProvider/PointCloudProvider signature change; scenery step needs full Points (x,y,z,intensity,classification,last_return), density >= 4.0 pts/m2, optional SourceInfo.classes; landcover kind added; ledger entry D-0037 appended (pending check) | T-19; evidence docs/pnoa/recon/v0.7.0-impact.md
2026-12-11 | docs/pnoa/decisions-ledger.yaml | Appended D-0038 completing D-0037: classes 3-6 confirmed present in the 9 pilot NPC02 tiles (inspection.md histogram), PDRF 8 confirmed, cordoba_pnoa provider must declare SourceInfo.classes 2,3,4,5,6 | T-19b; evidence docs/pnoa/research/sources/inspection.md, docs/pnoa/research/sources/tiles.md, src/acr_map_generator/core/laz.py, core/copc.py


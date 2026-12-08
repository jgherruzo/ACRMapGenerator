---
description: Verify rows in review against tests and the checklist
agent: qa-lead
---
Run /verify-loop for: $ARGUMENTS (T-ids in status review, or "all").

Full suite via `bash scripts/agents/run_tests.sh full`, then docs/pnoa/verify-checklist.md item by item, then `bash scripts/agents/run_pnoa.sh validate` if data exists. Write docs/pnoa/verify/verify-<date>.md. Reject failing rows to their lead with evidence; report the verdict to the director.

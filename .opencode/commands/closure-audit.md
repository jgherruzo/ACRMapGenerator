---
description: Blocking closure audit of the sprint
agent: spec-keeper
---
Run `python3 scripts/agents/closure_audit.py --sprint-branch "$ARGUMENTS"` and write docs/pnoa/closure/closure-<date>.md with its full output and your verdict. FAIL blocks the sprint close. Do not fix anything: list each discrepancy with the evidence so the human decides.

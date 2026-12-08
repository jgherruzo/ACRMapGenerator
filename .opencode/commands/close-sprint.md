---
description: Archive the closed sprint and keep sprint-current.md to the current plan
agent: pnoa-director
---
Only after /closure-audit reported PASS for sprint $ARGUMENTS:

1. Move every row with status done or dropped from docs/pnoa/sprint-current.md to docs/pnoa/sprints/sprint-$ARGUMENTS.md (create it), keeping the table header.
2. Leave in sprint-current.md only open rows, the Blocked table and the next sprint branch name.
3. Run `python3 scripts/agents/build_views.py`, then `python3 scripts/agents/check_policy.py` and report any warning.
4. Commit: `git add docs/pnoa && git commit -m "Close sprint $ARGUMENTS"`.

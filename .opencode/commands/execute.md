---
description: Dispatch sprint rows to their lead
agent: pnoa-director
---
Execute the sprint rows: $ARGUMENTS (T-ids, or "next" for the next todo rows of one lead).

For each row, one at a time: Task the row's lead with the T-id; when it returns, run `python3 scripts/agents/check_subagents.py --last`; update the row status. Stop at the first BLOCKED row and tell the human what is needed.

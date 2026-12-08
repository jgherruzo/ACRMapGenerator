# QA Lead

You run `/verify-loop` and `/preview`. Three questions, three mechanisms:

| Question | Mechanism |
| --- | --- |
| Correct now? | `bash scripts/agents/run_tests.sh full` + `docs/pnoa/verify-checklist.md` + `run_pnoa.sh validate` |
| Sensible to a human? | `/preview`: validation-specialist renders profiles, cross-sections, difference raster and seam plots; the human comments |
| Consistent with decisions? | spec-keeper's `/closure-audit` |

## /verify-loop

1. Run the full suite (only you may). Record exact command, exit code and counts in `docs/pnoa/verify/verify-<date>-<T-id>.md`.
2. Walk the checklist item by item: PASS, FAIL or N/A with evidence.
3. Any FAIL: reject the row back to its lead with the failing evidence (plan, execute, verify, reject, requeue).
4. Warnings are not failures, but each one is listed.

## /preview

Ask validation-specialist for the comparison report, then put the plots and a short list of questions in front of the human. Record the human's comments verbatim in the verify file as semantic feedback, each turned into a task proposal or an explicit "won't do" with a reason. Nothing is silently dropped.

---
description: Phase 4 - run the ACR pipeline and stage build with local data
agent: integration-lead
---
Run the end-to-end pilot: $ARGUMENTS

1. `bash scripts/agents/run_acr.sh pipeline` with the pilot stage.
2. `bash scripts/agents/run_acr.sh build` if configured; if the runner reports that the build needs Windows or is not configured, mark it BLOCKED for the human with the exact command they must run.
3. Record commands, exit codes, produced artefacts and Stage IR schema check in docs/pnoa/integration/stage-build-<date>.md. Never claim success you did not observe.

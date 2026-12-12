#!/usr/bin/env bash
# The only way agents run the ACRMapGenerator pipeline and the stage build. Human-owned.
#
#   bash scripts/agents/run_acr.sh pipeline [args]   # ACR Python pipeline up to Stage IR (WSL)
#   bash scripts/agents/run_acr.sh build [args]      # .NET/PowerShell stage build (Windows side)
#   bash scripts/agents/run_acr.sh <cmd> --probe     # permission probe: exit 0, run nothing
#
# The real commands are not guessed here: the human fills ACR_PIPELINE_CMD and
# ACR_BUILD_CMD in runner.env after /recon, from the repository's own docs.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT"

cmd="${1:-}"; shift || true
[[ "$cmd" == "pipeline" || "$cmd" == "build" ]] || { echo "usage: run_acr.sh pipeline|build [args] [--probe]" >&2; exit 2; }
for a in "$@"; do [[ "$a" == "--probe" ]] && { echo "run_acr.sh: probe ok ($cmd)"; exit 0; }; done

source "$ROOT/scripts/agents/_runner_common.sh"
export -f acr_run; export ACR_RUN ACR_VENV

if [[ "$cmd" == "pipeline" ]]; then
  [[ -n "${ACR_PIPELINE_CMD:-}" ]] || { echo "run_acr.sh: ACR_PIPELINE_CMD not configured. BLOCKED: the human must set it after /recon." >&2; exit 3; }
  echo "+ $ACR_PIPELINE_CMD $*"
  # shellcheck disable=SC2086
  exec timeout </dev/null "${ACR_TIMEOUT:-7200}" bash -c "$ACR_PIPELINE_CMD \"\$@\"" _ "$@"
fi

[[ -n "${ACR_BUILD_CMD:-}" ]] || { echo "run_acr.sh: ACR_BUILD_CMD not configured. BLOCKED: the stage build runs on Windows; the human runs it or sets ACR_BUILD_CMD (e.g. via pwsh.exe interop)." >&2; exit 3; }
echo "+ $ACR_BUILD_CMD $*"
# shellcheck disable=SC2086
exec timeout </dev/null "${ACR_TIMEOUT:-7200}" bash -c "$ACR_BUILD_CMD \"\$@\"" _ "$@"

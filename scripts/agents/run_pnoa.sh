#!/usr/bin/env bash
# The only way agents run preprocessing commands. Human-owned.
#
#   bash scripts/agents/run_pnoa.sh <subcommand> [args]   # see list below
#   bash scripts/agents/run_pnoa.sh <subcommand> --probe  # permission probe: exit 0, run nothing
#
# The data root comes from scripts/agents/runner.env, never from the command line,
# so agents never type paths outside the repository. Subcommands map 1:1 to
# `python -m pnoa_preprocessor.cli <subcommand>` in the isolated preprocessing env.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT"

SUBCOMMANDS="inspect manifest preprocess dtm dsm canopy intensity index validate compare fixtures seams"
sub="${1:-}"; shift || true
[[ " $SUBCOMMANDS " == *" $sub "* ]] || { echo "usage: run_pnoa.sh {${SUBCOMMANDS// /|}} [args]" >&2; exit 2; }
for a in "$@"; do [[ "$a" == "--probe" ]] && { echo "run_pnoa.sh: probe ok ($sub)"; exit 0; }; done

source "$ROOT/scripts/agents/_runner_common.sh"
: "${PNOA_DATA_ROOT:?set PNOA_DATA_ROOT in runner.env}"
: "${PNOA_CONFIG:=$ROOT/tools/pnoa_preprocessor/config.local.yaml}"

case "$PNOA_DATA_ROOT" in /mnt/*) echo "run_pnoa.sh: PNOA_DATA_ROOT is on a Windows drive; keep LiDAR data in the Linux filesystem" >&2; exit 4;; esac
export -f pnoa_run; export PNOA_RUN PNOA_VENV

if [[ "$sub" == "fixtures" ]]; then
  # synthetic test fixtures live in the repo, not in the data root
  echo "+ pnoa_run python tests/pnoa/fixtures/make_fixtures.py $*"
  exec timeout </dev/null "${PNOA_TIMEOUT:-7200}" bash -c 'pnoa_run python tests/pnoa/fixtures/make_fixtures.py "$@"' _ "$@"
fi

LOG_DIR="$PNOA_DATA_ROOT/logs"; mkdir -p "$LOG_DIR"
log="$LOG_DIR/$(date -u +%Y%m%dT%H%M%SZ)-$sub.log"
echo "+ pnoa_run python -m pnoa_preprocessor.cli $sub --root <PNOA_DATA_ROOT> --config $PNOA_CONFIG $*  (log: $log)"
timeout </dev/null "${PNOA_TIMEOUT:-7200}" bash -c 'pnoa_run python -m pnoa_preprocessor.cli "$@"' _ "$sub" \
  --root "$PNOA_DATA_ROOT" --config "$PNOA_CONFIG" "$@" 2>&1 | tee "$log"
exit "${PIPESTATUS[0]}"

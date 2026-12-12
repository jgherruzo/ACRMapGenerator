#!/usr/bin/env bash
# The only way agents run tests (lesson P8). Human-owned.
#
#   bash scripts/agents/run_tests.sh collect            # list tests, run nothing
#   bash scripts/agents/run_tests.sh unit [pytest args]   # tests/pnoa without integration/slow
#   bash scripts/agents/run_tests.sh pnoa [pytest args]   # all of tests/pnoa
#   bash scripts/agents/run_tests.sh agents [pytest args] # the team tooling tests (tests/agents)
#   bash scripts/agents/run_tests.sh full [pytest args]   # whole repository suite (qa-lead, /verify-loop only)
#   ... --probe                                         # permission probe: exit 0, run nothing
#
# Uses Linux venvs outside /mnt (scripts/agents/runner.env), a timeout and a
# global lock so only one test run happens at a time. The repo itself may be on C:.
# Temporary files go to $HOME/.cache (not /tmp, which can be a small tmpfs in WSL).
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT"

suite="${1:-}"; shift || true
for a in "$@"; do [[ "$a" == "--probe" ]] && { echo "run_tests.sh: probe ok ($suite)"; exit 0; }; done

source "$ROOT/scripts/agents/_runner_common.sh"

case "$suite" in
  collect) runner=acr_run;  args=(-m pytest --collect-only -q) ;;
  unit)    runner=pnoa_run; args=(-m pytest -q tests/pnoa -m "not integration and not slow") ;;
  pnoa)    runner=pnoa_run; args=(-m pytest -q tests/pnoa) ;;
  agents)  runner=pnoa_run; args=(-m pytest -q tests/agents) ;;
  full)    runner=acr_run;  args=(-m pytest -q) ;;
  *) echo "usage: run_tests.sh collect|unit|pnoa|agents|full [pytest args] [--probe]" >&2; exit 2 ;;
esac

export TMPDIR="${PNOA_TMP:-$HOME/.cache/pnoa-tmp}"
mkdir -p "$TMPDIR"
if [[ "$suite" != "collect" ]]; then
  [[ " $* " == *" --basetemp"* ]] || args+=(--basetemp "$TMPDIR/pytest-$suite")
  args+=(--durations=10)
fi

LOCK="${TEST_LOCK:-/tmp/pnoa-tests.lock}"
exec 9>"$LOCK"
if ! flock -w "${TEST_LOCK_WAIT:-600}" 9; then
  echo "run_tests.sh: another test run holds $LOCK" >&2; exit 5
fi

echo "+ $runner python ${args[*]} $*"
export -f acr_run pnoa_run
export ACR_RUN PNOA_RUN ACR_VENV PNOA_VENV
timeout </dev/null "${TEST_TIMEOUT:-1800}" bash -c '"$0" python "$@"' "$runner" "${args[@]}" "$@"

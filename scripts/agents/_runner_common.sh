# Sourced by run_tests.sh, run_pnoa.sh and run_acr.sh. Human-owned.
# Loads runner.env and enforces the environment rules (lesson P8):
#  - the repo may live on a Windows drive (/mnt/c/...) so the Windows builder sees it,
#  - but Python always runs from Linux venvs OUTSIDE /mnt (fast, no .exe interpreters).

ENV_FILE="$ROOT/scripts/agents/runner.env"
[[ -f "$ENV_FILE" ]] || { echo "$(basename "$0"): missing $ENV_FILE (copy runner.env.example and fill it)" >&2; exit 3; }
# shellcheck disable=SC1090
source "$ENV_FILE"

py="$(command -v python3 || true)"
[[ "$py" == *.exe ]] && { echo "$(basename "$0"): python resolves to a Windows interpreter ($py)" >&2; exit 4; }

for v in ACR_VENV PNOA_VENV; do
  val="${!v:-}"
  [[ -n "$val" ]] || { echo "$(basename "$0"): set $v in runner.env (a Linux path outside /mnt)" >&2; exit 4; }
  case "$val" in /mnt/*) echo "$(basename "$0"): $v=$val is on a Windows drive; put venvs in the Linux filesystem" >&2; exit 4;; esac
done

# uv honours UV_PROJECT_ENVIRONMENT: each project gets its own venv outside the repo.
acr_run()  { UV_PROJECT_ENVIRONMENT="$ACR_VENV"  $ACR_RUN  "$@"; }
pnoa_run() { UV_PROJECT_ENVIRONMENT="$PNOA_VENV" $PNOA_RUN "$@"; }

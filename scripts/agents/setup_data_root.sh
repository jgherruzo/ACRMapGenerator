#!/usr/bin/env bash
# Human-only helper: create the data root layout (SPEC 5.1) and freeze raw inputs.
#
#   bash scripts/agents/setup_data_root.sh               # create layout
#   bash scripts/agents/setup_data_root.sh --freeze-raw  # make raw/ read-only after downloading
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
# shellcheck disable=SC1090
source "$ROOT/scripts/agents/runner.env"
: "${PNOA_DATA_ROOT:?set PNOA_DATA_ROOT in runner.env}"

case "$PNOA_DATA_ROOT" in "$ROOT"|"$ROOT"/*) echo "PNOA_DATA_ROOT must be outside the git repository" >&2; exit 2;; esac

mkdir -p "$PNOA_DATA_ROOT"/{raw/laz,raw/elevation,raw/orthophoto,processed/pointcloud/classified,processed/pointcloud/ground,processed/terrain,processed/intensity,processed/metadata,logs}

if [[ "${1:-}" == "--freeze-raw" ]]; then
  # Windows Explorer copies into WSL leave <file>:Zone.Identifier streams; they are not data.
  find "$PNOA_DATA_ROOT/raw" -name '*:Zone.Identifier' -type f -delete 2>/dev/null || true
  ( cd "$PNOA_DATA_ROOT/raw" && find . -type f ! -name 'SHA256SUMS' ! -name '*:Zone.Identifier' -print0 | sort -z | xargs -0 -r sha256sum > SHA256SUMS )
  chmod -R a-w "$PNOA_DATA_ROOT/raw"
  echo "raw/ frozen read-only; checksums in raw/SHA256SUMS ($(wc -l < "$PNOA_DATA_ROOT/raw/SHA256SUMS") files)"
fi
echo "data root ready: $PNOA_DATA_ROOT"

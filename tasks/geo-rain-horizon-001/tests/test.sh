#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]//\\//}")" && pwd)"
ws="${VLE_WORKSPACE_DIR:-/workspace}"
logs="${VLE_LOG_DIR:-/logs/verifier}"
if [[ "${OSTYPE:-}" == msys* ]]; then here="$(cygpath -m "$here")"; fi
mkdir -p "$logs"
"${VLE_PYTHON:-python3}" -I "$here/evaluate.py" "$ws/answer.json" "$logs/reward.txt" "$logs/report.json"

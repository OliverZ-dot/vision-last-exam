#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]//\\//}")" && pwd)"
ws="${VLE_WORKSPACE_DIR:-/workspace}"
if [[ "${OSTYPE:-}" == msys* ]]; then here="$(cygpath -m "$here")"; fi
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
"${VLE_PYTHON:-python3}" "$here/recover.py" "$ws" > "$ws/answer.json"

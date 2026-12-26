#!/bin/sh
# Implements: work-contracts/WC-228-dma-intelligence-engineering.md WC228-R036 (Docker-only execution, one way to run Python)
# Constitutional basis: C-080
# The one command for Python in this repository: it runs inside the approved test-runner image, never on the host.
#   scripts/dpy.sh pytest tests/professional-runtime -q      (pytest, ruff, or a module: -m professional_evaluation.closure_simulation --write)
#   scripts/dpy.sh script path/to/file.py [args]             (a scratch or evidence script, mounted read-only from the working tree)
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/.." && pwd)
image=${WAOOAW_PY_IMAGE:-waooaw-platform-test-runner-python:local}
case "${1:-}" in
    pytest) shift; set -- python -m pytest -p no:cacheprovider "$@" ;;
    ruff) shift; set -- ruff "$@" ;;
    script) shift; set -- python "$@" ;;
    -m) set -- python "$@" ;;
    "") printf 'usage: %s pytest|ruff|script|-m ARGS\n' "$0" >&2; exit 2 ;;
esac
# WAOOAW_PACK_DIR: a directory outside the repository (a reviewer's sealed pack) mounted read-only at /pack; unset, nothing else is mounted.
exec docker run --rm -i --user "$(id -u):$(id -g)" -e HOME=/tmp -e GEMINI_API_KEY -e OPENAI_API_KEY -e PYTHONDONTWRITEBYTECODE=1 \
    -e PYTHONPATH=/workspace/scripts:/workspace/src/professional-runtime \
    ${WAOOAW_PACK_DIR:+-v "$WAOOAW_PACK_DIR:/pack:ro"} \
    -v "$root:/workspace" -w /workspace "$image" "$@"

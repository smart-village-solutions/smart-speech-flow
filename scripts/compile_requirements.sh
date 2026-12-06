#!/bin/bash
#
# Regenerate pinned Python requirements from *.in sources.
#

set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
VENV_DIR="${ROOT_DIR}/.venv-requirements"

python3 -m venv "${VENV_DIR}"
source "${VENV_DIR}/bin/activate"

pip install --upgrade pip pip-tools==7.7.0

cd "${ROOT_DIR}"

pip-compile --resolver=backtracking --output-file requirements-dev.txt requirements-dev.in

PIP_COMPILE="${VENV_DIR}/bin/pip-compile" ./scripts/generate_container_locks.sh "$@"

echo "Pinned requirements regenerated."

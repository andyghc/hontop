#!/usr/bin/env bash
# Hontop launcher — start the Honcho dashboard
# Usage: ./run.sh [port]
set -euo pipefail

PORT="${1:-8080}"
VENV_PYTHON="/usr/local/lib/hermes-agent/venv/bin/python"
APP_DIR="$(cd "$(dirname "$0")" && pwd)"

export HONCHO_API_URL="${HONCHO_API_URL:-http://localhost:8000}"
export HONCHO_WORKSPACE="${HONCHO_WORKSPACE:-hermes}"
export HONTOP_PORT="${PORT}"

echo "◈ Hontop starting..."
echo "  → Dashboard:  http://0.0.0.0:${PORT}"
echo "  → Honcho API: ${HONCHO_API_URL}"
echo "  → Workspace:  ${HONCHO_WORKSPACE}"

exec "${VENV_PYTHON}" "${APP_DIR}/app.py"

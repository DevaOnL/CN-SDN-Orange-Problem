#!/usr/bin/env bash
set -euo pipefail

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
VENV_DIR="$PROJECT_ROOT/.venv-ryu"
MANAGER="$VENV_DIR/bin/ryu-manager"
APP="$PROJECT_ROOT/controller/network_utilization_controller.py"

if [[ ! -x "$MANAGER" ]]; then
  echo "Missing $MANAGER"
  echo "Run ./scripts/setup_controller_env.sh first."
  exit 1
fi

exec "$MANAGER" "$APP"

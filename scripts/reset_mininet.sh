#!/usr/bin/env bash
set -euo pipefail

echo "[*] Warning: this cleanup also kills running ryu-manager processes"
echo "[*] Run this script before starting the controller"
echo "[*] Cleaning up stale Mininet state"
sudo mn -c || true

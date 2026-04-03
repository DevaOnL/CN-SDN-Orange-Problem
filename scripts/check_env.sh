#!/usr/bin/env bash
set -euo pipefail

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
LOCAL_RYU_MANAGER="$PROJECT_ROOT/.venv-ryu/bin/ryu-manager"

commands=(
  python3
  mn
  ovs-vsctl
  ovs-ofctl
  iperf3
  tshark
)

printf "%-14s %-10s %s\n" "command" "status" "path"
printf "%-14s %-10s %s\n" "--------------" "----------" "------------------------------"

for cmd in "${commands[@]}"; do
  if path="$(command -v "$cmd" 2>/dev/null)"; then
    printf "%-14s %-10s %s\n" "$cmd" "FOUND" "$path"
  else
    printf "%-14s %-10s %s\n" "$cmd" "MISSING" "-"
  fi
done

if [[ -x "$LOCAL_RYU_MANAGER" ]]; then
  printf "%-14s %-10s %s\n" "ryu-manager" "FOUND" "$LOCAL_RYU_MANAGER"
else
  if path="$(command -v ryu-manager 2>/dev/null)"; then
    printf "%-14s %-10s %s\n" "ryu-manager" "FOUND" "$path"
  else
    printf "%-14s %-10s %s\n" "ryu-manager" "MISSING" "-"
  fi
fi

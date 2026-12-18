#!/usr/bin/env bash
# Live terminal monitor for DE5a-Net batch silicon validation
set -u

REPO="/home/soc/spec-riscv"
PY="${REPO}/.venv/bin/python"
RENDER="${REPO}/fpga_de5a/scripts/render_monitor.py"

while true; do
    OUT="$("${PY}" "${RENDER}" 2>&1)"
    printf '\033[H\033[2J%s\n' "${OUT}"
    sleep 3
done

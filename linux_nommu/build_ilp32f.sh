#!/usr/bin/env bash
set -euo pipefail
cd /home/soc/spec-riscv/linux_nommu/buildroot
OUT=/home/soc/spec-riscv/linux_nommu/out_ilp32f
mkdir -p "$OUT"
echo "[$(date '+%H:%M:%S')] Configuring Buildroot (RV32IMAFC + ILP32F, no D)..."
make O="$OUT" BR2_DEFCONFIG=/home/soc/spec-riscv/linux_nommu/configs/de5a_spechdl_defconfig defconfig
echo "[$(date '+%H:%M:%S')] Verifying ISA/ABI:"
grep -E "BR2_RISCV_(ISA|ABI)" "$OUT/.config"
echo "[$(date '+%H:%M:%S')] Building (-j$(nproc))..."
make O="$OUT" -j"$(nproc)"
echo "[$(date '+%H:%M:%S')] BUILD COMPLETE!"
ls -lh "$OUT/images/"

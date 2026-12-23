#!/usr/bin/env bash
set -euo pipefail
cd /home/soc/spec-riscv/linux_nommu/buildroot
echo "[$(date '+%H:%M:%S')] Configuring Buildroot with de5a_spechdl_defconfig..."
make O=/home/soc/spec-riscv/linux_nommu/out BR2_DEFCONFIG=/home/soc/spec-riscv/linux_nommu/configs/de5a_spechdl_defconfig defconfig
echo "[$(date '+%H:%M:%S')] Building Linux 6.18.7 NOMMU + BusyBox initramfs + DTB (-j$(nproc))..."
make O=/home/soc/spec-riscv/linux_nommu/out -j"$(nproc)"
echo "[$(date '+%H:%M:%S')] BUILD COMPLETE!"
ls -lh /home/soc/spec-riscv/linux_nommu/out/images/

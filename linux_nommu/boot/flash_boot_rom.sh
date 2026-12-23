#!/usr/bin/env bash
set -euo pipefail
WORK=/home/soc/spec-riscv/fpga_de5a_avalon/build/pipe5_rv32imafcb_terra1_linux_soc
MIF=/home/soc/spec-riscv/linux_nommu/boot/boot.mif
Q19=/home/soc/intelFPGA_standard/19.1std/quartus/bin

echo "[$(date '+%H:%M:%S')] Atualizando ROM_I com boot.mif (sem recompilar!)..."
cp -f "$MIF" "$WORK/program_rom.mif"
cd "$WORK"
"$Q19/quartus_cdb" --update_mif de5a_avalon
"$Q19/quartus_asm" de5a_avalon
echo "[$(date '+%H:%M:%S')] Gravando SOF na DE5a-Net..."
cd /home/soc/spec-riscv
bash /home/soc/spec-riscv/fpga_de5a/scripts/program_fpga.sh "$WORK/output_files/de5a_avalon.sof"
echo "[$(date '+%H:%M:%S')] PRONTO! Resetando CPU e aguardando SpecHDL-BOOT ready..."

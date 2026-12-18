#!/usr/bin/env bash
# Fast ROM update without recompiling synthesis/fitter (Quartus 19.1 Standard)
# Usage: update_rom.sh <build_dir> <new_program.mif>
set -euo pipefail

if [[ $# -lt 2 ]]; then
    echo "Uso: $0 <build_dir> <novo_programa.mif>" >&2
    exit 1
fi

BUILD_DIR="$(cd "$1" && pwd)"
NEW_MIF="$(realpath "$2")"

export QUARTUS_ROOTDIR="/home/soc/intelFPGA_standard/19.1std/quartus"
export PATH="${QUARTUS_ROOTDIR}/bin:${PATH}"
export PERL5LIB="${QUARTUS_ROOTDIR}/linux64/perl/lib/5.28.1:${QUARTUS_ROOTDIR}/linux64/perl/lib/5.28.1/x86_64-linux:${QUARTUS_ROOTDIR}/linux64/perl/lib/site_perl/5.28.1:${QUARTUS_ROOTDIR}/linux64/perl/lib/site_perl/5.28.1/x86_64-linux${PERL5LIB:+:${PERL5LIB}}"

cp -f "${NEW_MIF}" "${BUILD_DIR}/program_rom.mif"
cd "${BUILD_DIR}"

echo "==> [1/2] quartus_cdb --update_mif de5a_spechdl ..."
"${QUARTUS_ROOTDIR}/bin/quartus_cdb" --update_mif de5a_spechdl

echo "==> [2/2] quartus_asm de5a_spechdl ..."
"${QUARTUS_ROOTDIR}/bin/quartus_asm" de5a_spechdl

echo "==> SOF atualizado: ${BUILD_DIR}/output_files/de5a_spechdl.sof"

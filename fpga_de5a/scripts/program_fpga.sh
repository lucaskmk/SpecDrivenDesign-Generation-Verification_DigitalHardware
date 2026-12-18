#!/usr/bin/env bash
# Program DE5a-Net over JTAG (avoids broken /usr/local/bin/quartus_pgm)
set -euo pipefail

if [[ $# -lt 1 ]]; then
    echo "Uso: $0 <arquivo.sof>" >&2
    exit 1
fi

SOF="$1"
if [[ ! -f "${SOF}" ]]; then
    echo "ERRO: SOF nao encontrado: ${SOF}" >&2
    exit 1
fi

if [[ -x /opt/intelFPGA_standard/25.1std/quartus/bin/quartus_pgm ]]; then
    QUARTUS_PGM="/opt/intelFPGA_standard/25.1std/quartus/bin/quartus_pgm"
else
    QUARTUS_PGM="/home/soc/intelFPGA_standard/19.1std/quartus/bin/quartus_pgm"
fi

echo "==> Gravando ${SOF} na DE5a-Net via ${QUARTUS_PGM}..."
"${QUARTUS_PGM}" -m jtag -c 1 -o "p;${SOF}"

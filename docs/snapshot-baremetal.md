# Snapshot estável bare-metal — 2026-12-18

Tag: `estavel-baremetal`.

Snapshot do estado de trabalho antes da continuação da evolução para Linux NOMMU.
Preserva o gerador, os validadores, as CPUs, os experimentos e a infraestrutura
FPGA existentes, incluindo a reorganização de experimentos em `experimentos/old/`.

Conforme o handoff em `status.txt`, 22 de 23 CPUs ativas passaram na DE5a-Net,
com 5/5 CRCs de CoreMark e ciclos iguais à simulação GHDL. A exceção registrada
é `hibrido_rv32i_orq_luna6_rtl_qwen4_35b_1`, incompatível com Quartus 19.1
pelo uso do operador `sra`. Este snapshot não constitui uma nova execução dos testes.

As especificações preliminares em `specs_linux_nommu/` e o perfil RV32A parcial
no juiz são preservados como trabalho em andamento. Linux NOMMU ainda não foi
validado. Os próximos passos estão em `status.txt`.

Arquivos ignorados pelo Git, incluindo `.env`, ambiente virtual, caches e saídas
locais, não integram o snapshot, exceto os dois relatórios de validação FPGA
explicitamente incluídos em `out/fpga_de5a_validation/`.

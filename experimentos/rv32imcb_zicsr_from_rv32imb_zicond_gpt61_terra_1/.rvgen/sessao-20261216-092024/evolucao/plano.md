# Plano de evolução: RV32IMB_ZICOND -> RV32IMCB_ZICOND_ZICSR

Origem: `experimentos/rv32imb_zicond_gpt61_terra_1`

## Linha de base (antes de mudar)

- spec-riscv-test (rv32imb_zicond): 48/48 casos
- register_file: 5/5 teste(s) de componente ok
- integer_alu: 5/5 teste(s) de componente ok
- cpu: 5/5 teste(s) de componente ok

## Entendimento da IA

The approved RV32IMB_Zicond single-cycle CPU must retain its existing instruction behavior while adding RV32C/Zca, Zicsr, minimal M-mode synchronous traps, and FENCE/HINT handling. Fetch now permits halfword-aligned PCs and mixed 16- and 32-bit instructions, with instruction-length-dependent sequential and link addresses. Unsupported encodings and misaligned data accesses must trap without partial effects. The external CPU interface remains unchanged. The baseline results establish prior behavior to preserve; they do not establish conformance to the new specification. This is a target design only; no files have been modified.

## Decomposição-alvo

| Bloco | Ação | De | O que muda |
|---|---|---|---|
| `register_file` | mantido (congelado) | register_file | None. Preserve the approved implementation and tests. |
| `integer_alu` | mantido (congelado) | integer_alu | None. Preserve the approved implementation and tests. |
| `compressed_decoder` | novo | - | Add a combinational RV32C instruction expander and legality classifier. |
| `csr_unit` | novo | - | Add M-mode CSR state, counter state, and synchronous trap/MRET updates. |
| `cpu` | muda | cpu | Integrate the compressed decoder and CSR unit; replace fixed pc+4 control with length-aware control; add complete legality checking, synchronous exception arbitration and side-effect suppression. |

## Removidos

- (nenhum)

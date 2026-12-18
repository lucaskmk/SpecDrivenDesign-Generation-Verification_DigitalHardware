# Plano de evolução: RV32IMB_ZICOND -> RV32IMFCB_ZICOND_ZICSR

Origem: `experimentos/pipe5_from_rv32imb_zicond_gpt61_terra_1`

## Linha de base (antes de mudar)

- spec-riscv-test (rv32imb_zicond): 48/48 casos
- register_file: 5/5 teste(s) de componente ok
- integer_alu: 5/5 teste(s) de componente ok
- instruction_decoder: 5/5 teste(s) de componente ok
- forwarding_unit: 5/5 teste(s) de componente ok
- hazard_control: 5/5 teste(s) de componente ok
- iterative_divider: 5/5 teste(s) de componente ok
- execute_control: 5/5 teste(s) de componente ok
- load_formatter: 5/5 teste(s) de componente ok
- cpu: 5/5 teste(s) de componente ok

## Entendimento da IA

The supplied baseline describes an approved RV32IMB_Zicond five-stage CPU; its reported test results establish a regression baseline, not compliance with the new specification. The target adds RV32F, RV32C/Zcf, Zicsr and synchronous M-mode traps while retaining the existing integer ISA, pipeline and iterative integer division. Fetch and links must support 16-bit alignment and mixed instruction lengths. FP introduces a writable f0, three-source hazards, exact IEEE-754 rounding and flags, and iterative divide/square root. CSR and FP state must be ordered precisely with traps, retirement and stores. FENCE and architectural HINTs execute as NOPs. This is a proposed decomposition based on the supplied architecture and contracts; no files have been modified or independently inspected.

## Decomposição-alvo

| Bloco | Ação | De | O que muda |
|---|---|---|---|
| `register_file` | muda | register_file | Retain the existing integer register-file behavior and adapt its declaration or integration as needed for the new CPU. |
| `integer_alu` | mantido (congelado) | integer_alu | None; retain the existing VHDL and tests. |
| `iterative_divider` | mantido (congelado) | iterative_divider | None; retain the existing VHDL and tests. |
| `load_formatter` | mantido (congelado) | load_formatter | None; retain the existing VHDL and tests. |
| `compressed_decoder` | novo | - | Add combinational instruction-length detection and RV32 Zca/Zcf expansion. |
| `fp_register_file` | novo | - | Add the architectural floating-point register bank. |
| `instruction_decoder` | muda | instruction_decoder | Extend decoding from the approved integer ISA to canonical RV32F, CSR and system instructions; distinguish legal NOPs from illegal encodings. |
| `forwarding_unit` | muda | forwarding_unit | Extend bypass and EX forwarding to three independently typed operands and both destination banks. |
| `hazard_control` | muda | hazard_control | Add typed three-source load-use detection, FP multicycle waits, serialization and precise-trap control. |
| `execute_control` | muda | execute_control | Use the instruction-specific sequential PC for links and support FP memory-address calculation. |
| `fp_arithmetic` | novo | - | Add an FP add, subtract, multiply and fused multiply-add datapath. |
| `fp_div_sqrt` | novo | - | Add an iterative FP division and square-root unit. |
| `fp_misc` | novo | - | Add FP comparison, classification, sign, move and conversion logic. |
| `csr_unit` | novo | - | Add serialized CSR access, M-mode state, counters and trap state. |
| `cpu` | muda | cpu | Integrate the expanded ISA, typed hazards, FP datapaths, CSR serialization and precise traps while preserving the fixed external interface and five-stage pipeline. |

## Removidos

- (nenhum)

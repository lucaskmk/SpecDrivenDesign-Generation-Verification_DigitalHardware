## Publica — incremento 6

Behavior: Combinational decoding of all six valid RV32I conditional branch instructions asserts is_branch, forwards the instruction funct3 selector onto branch_op, deasserts register writeback, memory write, load, jump, CSR, system, and illegal flags, and holds safe default selectors on all remaining output ports.
Coverage gap: Conditional branch instruction decoding (BEQ, BNE, BLT, BGE, BLTU, BGEU) and full 19-port output verification including is_branch, branch_op, and the system/CSR/load/illegal qualifiers
Prerequisites: Combinational instruction decoding path verified for LUI/AUIPC, OP, OP-IMM, and LOAD/STORE classes
New factor: Conditional branch decoding across the six signed and unsigned branch comparison conditions
Stimulus: Drive a legal RV32I assembly sequence containing all six conditional branch instructions (BEQ, BNE, BLT, BGE, BLTU, and BGEU) using distinct non-zero source registers and a non-zero branch offset, applying each assembled instruction word to the instr input.
Support/witness path: Direct public-port observation: control_unit is purely combinational and exposes all nineteen decoded control signals directly on its declared output ports without needing a support sequence.
Public observations: is_branch is asserted high for all six conditional branch instructions; branch_op matches the specific branch condition selector for BEQ, BNE, BLT, BGE, BLTU, and BGEU; reg_write, data_write, is_jal, is_jalr, is_load, is_csr, is_ecall, is_ebreak, is_mret, and is_illegal remain deasserted; alu_op, alu_src_a, alu_src_b, wb_sel, data_width, load_unsigned, and csr_op remain at their safe default encodings
Forbidden: Do not access internal VHDL signals or non-declared ports; Do not include illegal, reserved, or unallocated branch funct3 encodings without legal assembly syntax; Do not mix JAL, JALR, FENCE, Zicsr, or M-mode system instructions into this test case; Do not omit assertions on the newer CSR, system, load, or illegal output ports

## Publica — incremento 7

Behavior: Purely combinational decoding of RV32I unconditional jump instructions JAL and JALR, asserting reg_write and link writeback selection, asserting is_jal or is_jalr exclusively, selecting register-plus-immediate ALU inputs for JALR versus default ALU operand B for JAL, and keeping all unrelated flags and is_illegal deasserted.
Coverage gap: Unconditional jump instruction class (JAL, JALR) and link writeback / jump flag outputs (is_jal, is_jalr, wb_sel link selection)
Prerequisites: Combinational decoding of OP, OP-IMM, LOAD, STORE, and U-type instructions (approved cases 1-5); Combinational decoding of conditional BRANCH instructions across all 19 output ports (approved case 6)
New factor: Unconditional jump instruction decoding
Stimulus: Drive instr sequentially with valid RV32I JAL and JALR instructions assembled from legal source using non-zero register operands and non-zero offsets, allowing combinational settling after each input change.
Support/witness path: Direct combinational observation from the instr input port to all nineteen declared output ports of control_unit.
Public observations: Exact values on all nineteen declared output ports (alu_op, alu_src_a, alu_src_b, reg_write, wb_sel, data_write, data_width, load_unsigned, branch_op, is_branch, is_jal, is_jalr, is_load, is_csr, csr_op, is_ecall, is_ebreak, is_mret, is_illegal) showing link writeback selection, reg_write high, exclusive is_jal or is_jalr assertion, ALU operand B differentiation between JAL and JALR, and is_illegal low.
Forbidden: Illegal or unallocated encodings not accepted by assemble_rv32imcb_zicond_zicsr; Access to internal signals or non-declared ports; Clocked or sequential test steps

## Publica — incremento 7

Behavior: Combinational decoding of RV32I unconditional jump instructions JAL and JALR across all 19 declared output ports, selecting link writeback, distinguishing JAL from JALR operand-B muxing and jump flags, keeping reg_write asserted even when rd is x0, and keeping is_illegal deasserted.
Coverage gap: Unconditional jump instruction decoding (JAL, JALR)
Prerequisites: Combinational decoding of OP, OP-IMM, upper-immediate (LUI, AUIPC), and conditional BRANCH instructions already verified in the passing suite.
New factor: Unconditional jump control-transfer decoding (JAL, JALR)
Stimulus: A legal assembly program accepted by assemble_rv32imcb_zicond_zicsr containing representative RV32I JAL and JALR instructions covering both non-zero link registers and destination x0, with non-zero base register and signed offset variations, driving each assembled instruction onto the instr input and letting combinational logic settle.
Support/witness path: Direct combinational observation on the 19 declared output ports of control_unit after driving instr; no prior state or support sequence is required.
Public observations: Exact equality on all 19 output ports: JAL drives is_jal high, is_jalr low, alu_src_b to register rs2, wb_sel to link address, reg_write high, alu_op to addition, and is_illegal low; JALR drives is_jal low, is_jalr high, alu_src_b to I-immediate, wb_sel to link address, reg_write high, alu_op to addition, and is_illegal low, with all other memory, branch, CSR, and system flags deasserted.
Forbidden: Do not test malformed or illegal JALR funct3 encodings, unexpanded 16-bit compressed jumps, or internal decoder signals; do not omit any of the 19 output ports from assertions.

## Publica — incremento 8

Behavior: Combinational decoding of M-mode system instructions (ECALL, EBREAK, MRET) from the SYSTEM opcode with funct3 equal to zero, asserting the corresponding single-bit system flag exclusively while keeping reg_write, is_csr, is_illegal, and all remaining control outputs at their safe default values.
Coverage gap: M-mode system instruction decoding (ECALL, EBREAK, MRET)
Prerequisites: Combinational decoding across all nineteen output ports with non-system flags verified (covered by conditional branch and unconditional jump tests)
New factor: M-mode system instruction decoding via funct12
Stimulus: Legal assembly program containing ECALL, EBREAK, and MRET instructions applied to the instruction input.
Support/witness path: Direct combinational observation of the nineteen declared output ports for each applied system instruction with no prior state or support sequence required.
Public observations: ECALL asserts is_ecall exclusively; EBREAK asserts is_ebreak exclusively; MRET asserts is_mret exclusively. For all three instructions, is_csr, reg_write, data_write, is_branch, is_jal, is_jalr, is_load, load_unsigned, alu_src_a, and is_illegal are deasserted, while alu_op, alu_src_b, wb_sel, data_width, branch_op, and csr_op remain at their safe default values.
Forbidden: Do not include CSR instructions in this test; do not test illegal, reserved, or unallocated SYSTEM encodings such as WFI, SRET, URET, or non-zero rd/rs1 fields; do not compute binary or hex instruction encodings; do not reference internal signals.

## Publica — incremento 9

Behavior: Purely combinational decoding of all six Zicsr instructions under the SYSTEM opcode, asserting is_csr, propagating the funct3 operation code on csr_op, selecting CSR read data on wb_sel, asserting reg_write, keeping is_illegal deasserted regardless of rd, rs1/zimm, or CSR address mutability, and holding all other control flags at safe defaults.
Coverage gap: Zicsr CSR instruction decoding class (CSRRW, CSRRS, CSRRC, CSRRWI, CSRRSI, CSRRCI) driving CSR control flags, operation codes, and CSR writeback selection
Prerequisites: Combinational decoding of SYSTEM opcode non-CSR instructions (ECALL, EBREAK, MRET) verified across all nineteen public output ports
New factor: Zicsr CSR instruction decoding under the SYSTEM opcode
Stimulus: A scenario class composed of legal RV32IMCB_ZICOND_ZICSR assembly instructions covering all six Zicsr register and immediate variants (CSRRW, CSRRS, CSRRC, CSRRWI, CSRRSI, CSRRCI) targeting both read-write machine CSRs and read-only machine CSRs, including cases with zero destination register, zero source register, and zero immediate.
Support/witness path: Direct combinational observation on public ports; no support sequence is needed because control_unit has no internal state and exposes all decoded outputs directly.
Public observations: is_csr asserted high exclusively for all six Zicsr instructions; csr_op matching the respective Zicsr operation variant; wb_sel selecting CSR read data with reg_write asserted high, even when rd is x0; is_illegal deasserted low for both read-write and read-only CSR targets and for zero rs1 or zero immediate operands; alu_op, alu_src_a, alu_src_b, data_write, data_width, load_unsigned, branch_op, is_branch, is_jal, is_jalr, is_load, is_ecall, is_ebreak, and is_mret held at their inactive default values
Forbidden: Requiring internal signals or non-public hierarchy; Using reserved, illegal, unallocated, or malformed instruction encodings not accepted by assemble_rv32imcb_zicond_zicsr; Assuming clock or reset ports exist on control_unit; Requiring control_unit to suppress reg_write on rd=x0 or raise is_illegal based on CSR address mutability or zero rs1/zimm


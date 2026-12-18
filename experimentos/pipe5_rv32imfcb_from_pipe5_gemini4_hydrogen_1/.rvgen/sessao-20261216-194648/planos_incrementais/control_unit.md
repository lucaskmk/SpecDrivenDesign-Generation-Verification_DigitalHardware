## Publica — incremento 6

Behavior: Combinational decoding of unconditional jumps and conditional branches producing jump and branch control flags, branch comparison selectors, link-address writeback selection, ALU operand source selection, register-usage flags, and inactive FP, CSR, system, memory-write, and illegal-instruction outputs.
Coverage gap: RV32I control-transfer instruction decoding (JAL, JALR, BEQ, BNE, BLT, BGE, BLTU, BGEU) across all 29 declared control_unit output ports
Prerequisites: Combinational decoding of integer OP, OP-IMM, LOAD, STORE, LUI, and AUIPC instructions
New factor: Control-transfer instruction decoding
Stimulus: A legal RV32IMFCB_Zicond_Zicsr assembly scenario containing JAL, JALR, and all six conditional branch instructions (BEQ, BNE, BLT, BGE, BLTU, BGEU) using non-zero distinguishable register fields and non-zero offsets, driving each assembled instruction word onto the instruction input.
Support/witness path: Direct combinational observation on all 29 declared output ports for each assembled instruction word applied to the instruction input; no prior state or support sequence is required.
Public observations: For JAL, is_jal and reg_write are asserted with link writeback selection and deasserted source-register usage flags; for JALR, is_jalr, reg_write, I-immediate operand B selection, link writeback selection, and rs1 usage are asserted; for BEQ, BNE, BLT, BGE, BLTU, and BGEU, is_branch, the matching branch_op selector, and both rs1 and rs2 usage flags are asserted while register write and memory write remain deasserted; across all eight instructions, FP, CSR, ECALL, EBREAK, MRET, and illegal flags remain deasserted.
Forbidden: Do not inspect internal signals or unexposed decoder state; Do not test illegal, reserved, or unallocated encodings without legal assembly witnesses; Do not omit any of the 29 declared output ports when checking each decoded instruction

## Publica — incremento 7

Behavior: Combinational decoding of legal FENCE instructions with non-zero ordering operands as architectural NOPs across all twenty-nine output ports, asserting legal status with all side-effect, transfer, floating-point, system, and register-usage flags inactive.
Coverage gap: FENCE architectural NOP decoding across standard FENCE and FENCE.TSO variants
Prerequisites: Combinational decoding harness and full twenty-nine-port observation already verified by the passing control-transfer test.
New factor: Architectural NOP decoding for the FENCE instruction class
Stimulus: Legal RV32I FENCE instructions assembled from source, covering both a standard FENCE with active predecessor/successor operands and FENCE.TSO, applied to the instruction input.
Support/witness path: Direct combinational observation on all declared output ports without any auxiliary support sequence.
Public observations: All twenty-nine declared output ports hold their safe default values: legal status active, all selector outputs at their default zero selection, and all write, branch, jump, floating-point, CSR, system, and register-usage flags inactive.
Forbidden: Do not drive raw unallocated encodings or FENCE variants rejected by the assembler; do not inspect internal decoder signals; do not restrict assertions to a subset of the twenty-nine declared output ports.

## Publica — incremento 7

Behavior: Legal FENCE encodings, including standard FENCE and FENCE.TSO, decode as architectural NOPs with is_illegal deasserted and every state-modifying, control-transfer, floating-point, CSR, system, and source-register usage output held at its inactive default.
Coverage gap: FENCE architectural NOP decoding (FENCE and FENCE.TSO)
Prerequisites: Baseline combinational decoding and full 29-port inactive-default verification on control_unit (witnessed by test_control_unit_control_transfer_decoding)
New factor: FENCE architectural NOP decoding with is_illegal deasserted
Stimulus: Legal FENCE instruction scenarios covering standard FENCE ordering variants and FENCE.TSO expressed in valid assembly source and applied as combinational inputs.
Support/witness path: Direct combinational observation on all 29 declared output ports of control_unit; no support sequence is required.
Public observations: is_illegal is deasserted for both standard FENCE and FENCE.TSO; reg_write, fp_reg_write, data_write, is_branch, is_jal, is_jalr, is_fp, fp_uses_rm, fp_sets_flags, is_csr, is_ecall, is_ebreak, and is_mret are all deasserted; uses_rs1, uses_rs2, uses_fs1, uses_fs2, and uses_fs3 are all deasserted; alu_op, alu_src_a, alu_src_b, wb_sel, data_width, load_unsigned, branch_op, fpu_unit_sel, fpu_op, and csr_op all remain at their default zero values
Forbidden: Do not test illegal, reserved, or unallocated encodings without a legal assembly witness; Do not assert only a subset of the 29 declared output ports; Do not access internal signals or assume clock/reset ports

## Publica — incremento 7

Behavior: Combinational decoding of legal FENCE instructions (standard ordering FENCE, FENCE.TSO, and FENCE HINT variants with non-zero predecessor, successor, source, or destination fields) as legal architectural NOPs with is_illegal deasserted and all write, memory, control-transfer, FP, CSR, system, and register-usage outputs at their safe default values.
Coverage gap: FENCE architectural NOP decoding (including FENCE.TSO and non-zero HINT fields) across all 29 output ports
Prerequisites: Combinational decoding across all 29 declared control_unit output ports (witnessed by control-transfer test)
New factor: FENCE architectural NOP decoding producing safe default control outputs
Stimulus: Drive legal assembled FENCE instructions representing standard memory-ordering FENCE, FENCE.TSO, and FENCE HINT forms with non-zero register fields onto the instruction input and allow combinational settling.
Support/witness path: Direct combinational observation on all 29 declared output ports after driving each legal FENCE instruction word onto instr.
Public observations: All 29 output ports take their safe default zero values, confirming is_illegal is deasserted and no integer write, FP write, memory write, branch, jump, CSR, system trap, or source-register usage signal is asserted.
Forbidden: Do not drive reserved, malformed, or illegal FENCE encodings with non-zero funct3 that cannot be produced by assemble_rv32imfcb_zicond_zicsr; Do not inspect internal signals or hierarchy; Do not use clock edges or sequential assumptions on this combinational entity

## Publica — incremento 8

Behavior: Combinational decoding of all nine legal SYSTEM instructions into CSR, system-trap, register-write, writeback-source, and source-register usage outputs with zero illegal-instruction flags.
Coverage gap: SYSTEM instruction class (Zicsr CSR operations and M-mode trap/return instructions: CSRRW, CSRRS, CSRRC, CSRRWI, CSRRSI, CSRRCI, ECALL, EBREAK, MRET)
Prerequisites: Combinational decoding of OP, OP-IMM, LOAD, STORE, U-type, JAL/JALR, BRANCH, and FENCE NOP instructions already passing on declared control_unit ports
New factor: SYSTEM opcode instruction decoding
Stimulus: Drive legal assembled RV32IMFCB_Zicond_Zicsr instructions from the SYSTEM class onto the instruction input port: register-source CSR operations (CSRRW, CSRRS, CSRRC) using non-zero general-purpose source and destination registers and a valid CSR address, immediate-source CSR operations (CSRRWI, CSRRSI, CSRRCI) using non-zero immediate and destination fields, plus the M-mode system instructions ECALL, EBREAK, and MRET.
Support/witness path: Direct public combinational observation from the instruction input port to all twenty-nine declared output ports of control_unit after combinational settling, with no sequential setup or support sequence required.
Public observations: Assert exact values across all twenty-nine output ports for each of the nine instructions: for CSRRW, CSRRS, and CSRRC assert is_csr=1, csr_op matching each instruction selector, wb_sel selecting CSR read data, reg_write=1, uses_rs1=1, and all other action/FP/illegal outputs cleared; for CSRRWI, CSRRSI, and CSRRCI assert the same CSR and writeback outputs except uses_rs1=0; for ECALL, EBREAK, and MRET assert only is_ecall=1, is_ebreak=1, or is_mret=1 respectively while reg_write, is_csr, FP, memory, branch, usage, and is_illegal outputs remain 0 and selector outputs hold safe defaults.
Forbidden: Do not drive illegal, unallocated, or malformed SYSTEM encodings not accepted by the assembler; Do not include RV32F floating-point instructions in this case; Do not reference internal signals, clock edges, or Python/Cocotb constructs in the scenario description

## Publica — incremento 9

Behavior: Purely combinational decoding of all 26 legal canonical RV32F instructions to assert is_fp, distinguish integer vs. floating-point register writes and source operand usage (uses_rs1, uses_fs1, uses_fs2, uses_fs3), route FPU sub-units and operations (fpu_unit_sel, fpu_op), drive memory access controls for FLW and FSW, indicate rounding-mode and fflags sensitivity (fp_uses_rm, fp_sets_flags), and clear is_illegal and unrelated integer/system flags.
Coverage gap: Exhaustive Instruction-Class Matrix: RV32F single-precision floating-point instruction decoding (all 26 canonical RV32F instructions across LOAD-FP, STORE-FP, FMA, and OP-FP)
Prerequisites: Combinational decoding of integer LOAD and STORE instructions across data_write, data_width, wb_sel, and uses_rs1; Combinational decoding of integer OP, OP-IMM, control-transfer, FENCE, and SYSTEM instructions across all 29 output ports
New factor: Combinational decoding of canonical RV32F single-precision floating-point instructions across the control_unit outputs
Stimulus: Legal canonical RV32F assembly instructions covering floating-point load and store (FLW, FSW), all four fused multiply-add instructions (FMADD.S, FMSUB.S, FNMSUB.S, FNMADD.S), single-precision compute operations (FADD.S, FSUB.S, FMUL.S, FDIV.S, FSQRT.S), sign-injection operations (FSGNJ.S, FSGNJN.S, FSGNJX.S), min/max operations (FMIN.S, FMAX.S), comparisons (FEQ.S, FLT.S, FLE.S), integer-float conversions (FCVT.W.S, FCVT.WU.S, FCVT.S.W, FCVT.S.WU), raw moves (FMV.X.W, FMV.W.X), and classification (FCLASS.S), instantiated with non-zero mutually distinguishable register fields and valid rounding modes including dynamic rounding.
Support/witness path: Direct combinational observation on control_unit output ports after driving each assembled RV32F instruction on instr; no sequential setup or support transaction is required.
Public observations: All 29 declared output ports (alu_op, alu_src_a, alu_src_b, reg_write, wb_sel, data_write, data_width, load_unsigned, branch_op, is_branch, is_jal, is_jalr, fp_reg_write, is_fp, fpu_unit_sel, fpu_op, fp_uses_rm, fp_sets_flags, uses_rs1, uses_rs2, uses_fs1, uses_fs2, uses_fs3, is_csr, csr_op, is_ecall, is_ebreak, is_mret, is_illegal) matching the normative RV32F decode table for each of the 26 instructions; Distinctness of (fpu_unit_sel, fpu_op) across all 24 FPU-compute instructions; Mutual exclusivity among reg_write, fp_reg_write, and data_write, and is_illegal deasserted for every valid RV32F instruction
Forbidden: Do not access internal signals, hierarchy, or unexposed architecture state; Do not include reserved, unallocated, or illegal encodings that cannot be assembled as legal RV32IMFCB_Zicond_Zicsr source; Do not omit any of the 29 declared output ports from assertions; Do not instantiate VHDL memories or assume sequential/clocked behavior


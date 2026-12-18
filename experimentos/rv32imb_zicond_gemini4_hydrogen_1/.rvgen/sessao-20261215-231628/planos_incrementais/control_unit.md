## Publica — incremento 1

Behavior: Combinational decoding of legal OP-class register-register instructions across RV32I, RV32M, Zba, Zbb, Zbs, and Zicond into distinct alu_op selectors while driving register operand muxes, enabling register writeback from the ALU result, and keeping memory, branch, and jump controls deasserted.
Coverage gap: OP register-register instruction class decoding across RV32I, RV32M, Zba, Zbb, Zbs, Zicond
Prerequisites: Basic OP-class alu_op combinational decoding verified by test_control_unit_sub_smoke
New factor: OP register-register funct7 differentiation across shared funct3 groups
Stimulus: Drive legal OP-class register-register instructions from RV32I, RV32M, Zba, Zbb (using zero register rs2 for ZEXT.H), Zbs, and Zicond covering all shared funct3 groups and distinct funct7 values with non-zero distinguishable register specifiers.
Support/witness path: Direct combinational propagation from the instr input port to all twelve declared output ports of control_unit.
Public observations: alu_op equals the exact operation selector specified for each legal OP instruction; alu_src_a selects rs1 and alu_src_b selects rs2; reg_write is asserted and wb_sel selects the ALU result; data_write, load_unsigned, is_branch, is_jal, and is_jalr remain deasserted with default data_width and branch_op
Forbidden: Do not test reserved, illegal, or unallocated encodings lacking legal RV32IMB_Zicond assembly representation; Do not access internal hierarchy or assume clk or rst ports; Do not omit any of the twelve declared output ports from assertions

## Publica — incremento 2

Behavior: Combinational decoding of all 21 OP-IMM instructions so that operand A selects rs1, operand B selects the I-type immediate, register writeback is enabled from the ALU result, memory and control-transfer controls remain deasserted, and each mnemonic maps to its specified ALU operation without immediate-field aliasing.
Coverage gap: OP-IMM immediate-operand instruction class (all 21 RV32I, Zbb, and Zbs OP-IMM instructions)
Prerequisites: Passing combinational decode witnesses for register-register OP instructions across RV32I, M, Zba, Zbb, Zbs, and Zicond in test_control_unit_sub_smoke and test_control_unit_op_funct7_decoding.
New factor: OP-IMM immediate-operand instruction decoding
Stimulus: A scenario class consisting of legal RV32IMB_Zicond OP-IMM assembly instructions covering all 21 arithmetic, comparison, logical, shift, bit-manipulation, rotate, and unary bit or byte operations with distinct non-zero register operands, boundary shift amounts at minimum and maximum values, and immediate operands on non-shift operations including bit patterns that resemble Zbb or Zbs sub-opcodes.
Support/witness path: Direct combinational observation on the 12 declared output ports of control_unit after driving each legal instruction on the instruction input port; no support sequence or prior state is needed.
Public observations: Exact values on all 12 declared output ports for each of the 21 OP-IMM instructions: operand A selects rs1, operand B selects the I-type immediate, register write enable is asserted, writeback selects the ALU result, store write enable, load unsigned flag, branch flag, jump flags remain deasserted, data width and branch operation stay at their defaults, and the ALU operation output matches each instruction's normative code.
Forbidden: Do not access internal signals or non-public hierarchy, do not supply illegal, reserved, or unallocated encodings rejected by assemble_rv32imb_zicond, and do not mix loads, stores, branches, jumps, or upper-immediate instructions into this test case.

## Publica — incremento 3

Behavior: Combinational decoding of all RV32I LOAD and STORE instructions on all twelve output ports of control_unit, establishing distinct data_width values across byte/halfword/word accesses, load_unsigned differentiation between signed and unsigned loads, wb_sel memory-load routing on loads, data_write assertion with reg_write suppression on stores, and S-immediate versus I-immediate alu_src_b selection.
Coverage gap: Exhaustive decoding of the RV32I memory-access control classes (all five LOAD instructions LB, LH, LW, LBU, LHU and all three STORE instructions SB, SH, SW), including memory write enable, access width encoding, unsigned load extension select, S-immediate operand selection, load-data writeback selection, and store writeback suppression.
Prerequisites: Combinational OP instruction decoding across all 37 register-register instructions (lote-001-caso-01.py); Combinational OP-IMM instruction decoding with I-immediate alu_src_b selection and alu_op discrimination (lote-002-caso-01.py)
New factor: Memory-access control decoding across all RV32I LOAD/STORE instructions
Stimulus: A sequence of legal RV32I assembly instructions covering every load mnemonic (signed byte, signed halfword, word, unsigned byte, unsigned halfword) and every store mnemonic (byte, halfword, word) using distinct non-zero source/destination registers and non-zero signed offsets accepted by assemble_rv32imb_zicond.
Support/witness path: Direct combinational observation on the declared ports of control_unit; no sequential support sequence or auxiliary state setup is required because every output is a pure combinational function of instr.
Public observations: For LB, LH, LW, LBU, and LHU: alu_op selects addition, alu_src_a selects rs1, alu_src_b selects I-type immediate, reg_write is asserted, wb_sel selects load data from memory, data_write is deasserted, data_width encodes byte for LB/LBU, halfword for LH/LHU, and word for LW, load_unsigned is deasserted for LB/LH/LW and asserted for LBU/LHU, and branch_op/is_branch/is_jal/is_jalr remain deasserted at their defaults.; For SB, SH, and SW: alu_op selects addition, alu_src_a selects rs1, alu_src_b selects S-type immediate, reg_write is deasserted, wb_sel remains at ALU-result default, data_write is asserted, data_width encodes byte for SB, halfword for SH, and word for SW, load_unsigned is deasserted, and branch_op/is_branch/is_jal/is_jalr remain deasserted at their defaults.
Forbidden: Do not include illegal, reserved, or unallocated load/store funct3 encodings that cannot be assembled as legal RV32IMB_Zicond instructions.; Do not include upper-immediate, jump, or conditional branch instructions in this case.; Do not access internal signals or hierarchy outside the twelve declared output ports and instr input.; Do not omit assertions on any of the twelve declared output ports for any tested instruction.

## Publica — incremento 4

Behavior: Combinational decoding of U-type upper-immediate instructions (LUI and AUIPC), selecting the U-immediate for ALU operand B, toggling ALU operand A between rs1 and PC, selecting ALU pass-B versus ALU add, enabling ALU-result register writeback, and keeping memory write and control-transfer flags deasserted.
Coverage gap: U-type upper-immediate instruction class (LUI and AUIPC)
Prerequisites: Combinational instruction decoding on public ports verified across OP, OP-IMM, LOAD, and STORE classes; ALU-result register writeback path and ALU add operation verified in OP and OP-IMM suites
New factor: U-type upper-immediate instruction decoding
Stimulus: Legal RV32I U-type assembly instructions for LUI and AUIPC sharing the same non-zero destination register and non-zero upper immediate value so only the instruction opcode differs between the two cases.
Support/witness path: None required; control_unit is purely combinational and exposes all twelve decoded control signals directly on its declared output ports.
Public observations: All twelve declared output ports match the normative decode specification for both LUI and AUIPC; LUI and AUIPC both select U-immediate for operand B, enable register writeback from the ALU result, and keep memory and control-transfer outputs deasserted; LUI selects rs1 for operand A with the ALU pass-B operation, whereas AUIPC selects PC for operand A with the ALU add operation
Forbidden: Do not include illegal, reserved, unallocated, or malformed instruction encodings.; Do not combine BRANCH, JAL, or JALR control-transfer instruction classes into this case.; Do not reference internal VHDL signals or assume clock or reset ports.; Do not calculate binary encodings, instruction words, hex literals, Python code, Cocotb calls, or test steps in the stimulus description.


## Publica — incremento 1

Behavior: A canonical register-register arithmetic word is decoded as a register-writing ALU instruction. It writes rd from the ALU result, uses rs1 and rs2 as ALU operands, has no memory access, and is not a jump or branch. Width is the inactive value.
Coverage gap: Control-flag and operand/result routing for the OP (register-register) class. The only passing witness observes alu_op for SUB. No test yet observes reg_write, mem_write, mem_read, alu_src_a_pc, alu_src_b_imm, result_sel, is_jal, is_jalr, is_branch or data_width for any class.
Prerequisites: Smoke test: driving instr and reading a public output after a Timer settle works for the OP class (SUB selects alu_op 0001).
New factor: Non-ALU-op control outputs for the OP class (writeback, operand select, result source, memory and jump flags)
Stimulus: Drive one canonical OP-class word with a non-zero rd and the base funct7, using a funct3 whose alu_op is already understood. Settle combinationally, then read every output other than alu_op. Do not vary any other word.
Support/witness path: None needed. All focal outputs are directly observable on the public output ports after the combinational settle.
Public observations: reg_write is 1; mem_write is 0; mem_read is 0; alu_src_a_pc is 0; alu_src_b_imm is 0; result_sel is 00; is_jal is 0; is_jalr is 0; is_branch is 0; data_width is 00
Forbidden: Do not use instr(30) as the varied factor, since the SUB smoke test already covers it; Do not add a second instruction class or a second word in this case; Do not assert alu_op beyond the value already witnessed; Do not use reserved, illegal or malformed encodings; Do not use clocks, resets, a PC, memories or internal signals; Do not assert behavior of non-canonical (Group N) words; Do not enumerate funct3 values or register fields; Do not write binary encodings, hex literals or cocotb steps in the stimulus description

## Publica — incremento 2

Behavior: A canonical non-shift OP-IMM word with a non-zero rd selects the I immediate as ALU operand B (alu_src_b_imm='1'). It keeps rs1 as operand A, writes the ALU result to rd, and has no memory, jump or branch activity. alu_op is ADD and data_width is '00'.
Coverage gap: OP-IMM class decode (sections 2 and 3 of the strategy): the immediate-operand select for a register-immediate ALU instruction has no public-port witness. The current suite covers only the OP class (alu_src_b_imm='0') and one SUB alu_op check. No test drives any instruction whose ALU operand B is the immediate.
Prerequisites: The approved OP-class case already passes. It witnesses reg_write='1', alu_src_a_pc='0', result_sel='00' and all memory, jump and branch flags at '0' for a register-register ALU word. Combinational settling after a change of instr is already exercised by both existing tests.
New factor: ALU operand B selected from the immediate instead of rs2
Stimulus: Scenario class: one legal, canonical, non-shift register-immediate arithmetic instruction (plain add-immediate) with a small positive immediate, a non-zero rd and ordinary non-zero source registers. Build the word with assemble_rv32i. Do not use a shift form. Do not use an immediate whose bit 10 is set. Do not use a funct3 other than the plain add-immediate one. This keeps alu_op and instr(30) unchanged relative to the accumulated suite, so the only new variable is the operand-B select.
Support/witness path: None needed. Every output is directly observable on the public ports after the combinational settle.
Public observations: After the Timer settle, assert alu_src_b_imm='1', reg_write='1', alu_src_a_pc='0', result_sel="00", mem_write='0', mem_read='0', is_jal='0', is_jalr='0', is_branch='0', alu_op="0000" and data_width="00". Only alu_src_b_imm is the newly covered fact. The other assertions repeat the OP-class witness and serve as the baseline for the unchanged outputs.
Forbidden: Do not use an immediate with bit 10 set, a shift form, or an instr(30)=1 OP-IMM edge. Do not use a non-add funct3, a load, store, branch, jump, LUI or AUIPC. Do not use a reserved, illegal or non-canonical encoding. Do not flip ignored fields, sweep funct3 values, or enumerate registers or immediates. Do not require any internal signal, PC, RAM/ROM model, clock, reset, binary encodings, hex words or Python/Cocotb step details in the plan. Do not repeat the OP-class case with different literals.

## Publica — incremento 3

Behavior: A canonical word-sized store asserts mem_write and does not write a register. It uses the immediate as ALU operand B with rs1 as operand A and ADD, so the ALU computes the data address. It has no load, jump or branch activity.
Coverage gap: STORE class (SB/SH/SW) has no public-port witness. mem_write has only been observed at '0'. The reg_write='0' case for a non-branch class and the STORE operand routing are also unobserved.
Prerequisites: OP-IMM witness: alu_src_b_imm='1', alu_src_a_pc='0', alu_op ADD and result_sel '00' for an ordinary word (lote-002-caso-01); Baseline of no memory or jump activity for a non-memory class (lote-001-caso-01 and lote-002-caso-01); Combinational settling after driving instr, as in the existing tests
New factor: mem_write asserted by a store word
Stimulus: Drive one canonical store-word instruction (a word-sized store with a small positive offset, non-zero base and data registers) through assemble_rv32i as legal source. Let the combinational outputs settle. Nothing else varies relative to the accumulated suite: it is a single instruction class change from OP-IMM to STORE.
Support/witness path: None needed. mem_write is directly observable on the public output port after driving instr.
Public observations: mem_write = 1; reg_write = 0; mem_read = 0; alu_src_a_pc = 0; alu_src_b_imm = 1; alu_op = 0x0 (ADD); result_sel = 0x0; is_jal = 0; is_jalr = 0; is_branch = 0
Forbidden: Do not assert data_width slicing. That is a separate factor, and no data_width value is asserted here.; Do not use reserved store funct3 values (N7) or any malformed or illegal encoding.; Do not repeat another store width, or a different offset, as new evidence.; Do not combine this with load, branch, jump, LUI or AUIPC behavior.; Do not require internal signals, reset gating (Group I), a clock, or a PC or data-memory model.; Do not calculate or hard-code instruction words, and do not use literals other than the assembled word.

## Publica — incremento 4

Behavior: A canonical word load (LW) with non-zero rd and rs1 asserts mem_read and writes rd from the load-data source (result_sel='01'). It uses rs1 plus the immediate as the address through the ALU ADD, with no memory write and no jump or branch flags.
Coverage gap: LOAD class decode (mem_read and result_sel for load data) has no public-port witness. The suite covers only OP (xor), OP-IMM (addi small immediate), STORE (sw) and the SUB alu_op smoke case. Strategy items 3 and 4 claim result_sel='01' for LOAD and mem_read='1' only for loads, and neither has a witness yet.
Prerequisites: Passing witnesses already exist for: the immediate as ALU operand B with reg_write='1' and alu_op ADD (ADDI case); the address-computation routing a_pc='0', b_imm='1', alu_op ADD (SW case); mem_write='0' and result_sel='00' on non-store words (OP and ADDI cases); and word width 'data_width=10' (SW case, whose width path is the same funct3 slice).
New factor: Register write-back value sourced from load data (result_sel='01') with mem_read asserted
Stimulus: Assemble one legal canonical load-word instruction (lw) with a non-zero destination register, a non-zero base register and a small positive offset. Drive it alone on instr, let the combinational logic settle, and read all 11 outputs. No other word is applied.
Support/witness path: None needed. The focal behavior is directly observable on the public control outputs of this single word.
Public observations: mem_read='1'; result_sel='01'; reg_write='1'; mem_write='0'; alu_src_a_pc='0'; alu_src_b_imm='1'; alu_op='0000'; is_jal='0'; is_jalr='0'; is_branch='0'; data_width='10'.
Forbidden: Do not use reserved load funct3 values (011, 110, 111) or other load widths (lb, lh, lbu, lhu), because they repeat the same causal relation or are Group N. Do not mix in branch, jump, LUI or AUIPC words, shifts, instr(30) variations, ignored-field flips or sweeps. Do not use a clock, RAM or ROM models, internal signals, or hand-computed encodings. Do not assert anything about the load data value or the data address, since this component does not see them. Do not re-count the SW address-path facts as new coverage.


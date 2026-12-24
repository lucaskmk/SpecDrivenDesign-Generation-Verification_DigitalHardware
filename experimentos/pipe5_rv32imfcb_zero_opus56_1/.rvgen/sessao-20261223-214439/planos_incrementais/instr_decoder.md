## Publica — incremento 1

Behavior: A legal OP-IMM instruction other than ADDI selects its own ALU operation: XORI drives alu_op to the contract's XOR code (decimal 5) instead of the default ADD code (decimal 0).
Coverage gap: Test strategy section 3 (ALU operation selection): no passing test observes alu_op. The only existing witness checks the I-format immediate value of ADDI, so there is no evidence that the instruction encoding selects a non-default integer ALU operation.
Prerequisites: The passing smoke_addi_immediate test shows that a legal OP-IMM instruction with a small positive I-format immediate is accepted at the public inputs and produces a settled combinational output.
New factor: ALU operation selection by the instruction encoding
Stimulus: Apply one legal XORI instruction with distinct nonzero source and destination integer registers and a small positive immediate. Keep the compressed-illegal input inactive, the dynamic rounding mode at round-to-nearest-even and the FP state at Initial, as in the existing smoke test. The instruction stays in the already witnessed OP-IMM class and I format, so only the selected operation is new.
Support/witness path: No support sequence is needed. The component is purely combinational and the focal behavior is directly observable on the public output alu_op after the inputs settle.
Public observations: alu_op equals the contract's XOR operation code, decimal 5; illegal is 0, confirming that the selected operation belongs to a legally decoded instruction
Forbidden: Do not access internal signals, hierarchy or undeclared ports; Do not introduce a clock or reset, since the entity has neither; Do not use reserved, illegal, unallocated or malformed instruction encodings; Do not repeat the ADDI immediate-value check as the focal evidence; Do not enumerate other ALU operations, registers or immediate values; Do not add register-register, memory, control-transfer, CSR or floating-point instructions to this case; Do not remove or weaken the existing smoke test

## Publica — incremento 2

Behavior: For the same ALU operation, the instruction form determines the source of ALU operand B: the immediate form drives op_b_imm to 1 and the register form drives op_b_imm to 0.
Coverage gap: Test strategy section 3, operand selection: no passing test observes op_b_imm, so the choice between the rs2 register value and the immediate as ALU operand B has no public-port witness. The current suite only witnesses the I immediate value (ADDI) and a non-default alu_op (XORI).
Prerequisites: smoke_addi_immediate: a legal OP-IMM instruction produces its I immediate on imm; xori_selects_xor_alu_operation: the immediate form of XOR decodes as legal and selects the XOR ALU operation
New factor: ALU operand B source selection
Stimulus: Apply two legal instructions to the combinational decoder, one after the other: the immediate form of XOR, then the register form of XOR. Both use the same nonzero destination and the same nonzero first source register. The register form uses a distinct nonzero second source register. Hold illegal_c inactive, frm at a valid mode and fs not Off for both, so that only the instruction form changes.
Support/witness path: Support: the immediate form of XOR is already witnessed as legal and as selecting the XOR operation, and here it is only the contrast reference. Equal alu_op and illegal=0 for both forms establish that the pair differs in form, not in operation. These support facts are not counted as new coverage. The focal behavior is directly observable on op_b_imm, so no further witness transaction is needed.
Public observations: illegal is 0 for both instructions (support); alu_op is the XOR code for both instructions (support); op_b_imm is 1 for the immediate form of XOR (focal); op_b_imm is 0 for the register form of XOR (focal)
Forbidden: Accessing internal signals or any port not declared in the instr_decoder entity; Using clock, reset or clock-edge triggers, because the entity is purely combinational; Using reserved, illegal, unallocated or malformed instruction encodings; Checking only the register form, because op_b_imm=0 is also the default value and needs the contrast with the immediate form; Enumerating other ALU operations, register numbers or immediate values; Adding focal assertions about register use, write enables, result selection, memory, floating-point, CSR or system controls; Repeating the ADDI immediate value check or presenting the XOR alu_op check as new coverage

## Publica — incremento 3

Behavior: The decoded instruction determines the ALU operand A source reported on op_a_sel: zero for LUI, pc for AUIPC and rs1 for ADDI.
Coverage gap: Test strategy section 3, ALU operand A selection: no passing test observes op_a_sel, so there is no public-port witness that the instruction class selects rs1, pc or zero as operand A.
Prerequisites: A legal OP-IMM instruction decodes with its I immediate on imm (witnessed by smoke_addi_immediate).; The instruction determines the ALU operation on alu_op (witnessed by xori_selects_xor_alu_operation).; The instruction form determines the ALU operand B source on op_b_imm (witnessed by xor_form_selects_alu_operand_b_source).
New factor: ALU operand A source selection
Stimulus: Apply three legal assembled instructions one after another: a LUI, an AUIPC and an ADDI. All three use the same nonzero destination register, and the ADDI uses a nonzero source register. Hold illegal_c inactive, frm at a valid rounding mode and fs not Off throughout, so that only the instruction changes.
Support/witness path: op_a_sel is directly observable on a public port, so no support sequence is needed. As support only, check that illegal is inactive for each instruction to confirm that the stimulus was accepted as legal. This check does not count as new coverage.
Public observations: op_a_sel reports the zero source for LUI.; op_a_sel reports the pc source for AUIPC.; op_a_sel reports the rs1 source for ADDI.; Support: illegal is inactive for all three instructions.
Forbidden: Do not access internal signals, processes or hierarchy of the entity.; Do not use reserved, illegal, unallocated or malformed instruction encodings.; Do not drive or wait on a clock or reset, because the entity has neither.; Do not count immediate generation, alu_op selection or op_b_imm selection as newly covered behavior.; Do not add branch, jump, memory, floating-point, CSR or system instructions to this case.; Do not enumerate registers, immediates or other operand values.

## Publica — incremento 4

Behavior: For register-register integer instructions with identical register fields, the decoder selects the ALU as the result source for ADD and the multiplier as the result source for MUL.
Coverage gap: Test strategy 4 (Result and FP operation routing): no passing test observes result_sel, so there is no evidence that the instruction selects a result source other than the integer ALU.
Prerequisites: A legal register-form OP instruction is decoded with illegal deasserted (witnessed by the XOR half of xor_form_selects_alu_operand_b_source).; The instruction encoding determines alu_op (witnessed by xori_selects_xor_alu_operation).; The register form selects rs2 as ALU operand B (witnessed by xor_form_selects_alu_operand_b_source).
New factor: Result source selection on result_sel
Stimulus: Apply two legal assembly instructions one after the other, a register-form ADD and a MUL, with the same nonzero destination and the same distinct nonzero source registers. Hold illegal_c inactive, frm at a valid rounding mode and fs at a non-Off state, so that only the instruction operation changes.
Support/witness path: No support sequence is needed because result_sel is a declared output of this combinational entity. As support only, check that illegal is deasserted for both instructions to confirm that the stimuli are accepted as legal.
Public observations: Focal: result_sel selects the ALU source for ADD.; Focal: result_sel selects the MUL source for MUL.; Support: illegal is deasserted for both instructions.
Forbidden: Accessing internal signals or any port not declared by instr_decoder; Using reserved, illegal, unallocated or malformed encodings; Assuming a clock, a reset or stored state; Checking the numerical product or sum, which this entity does not compute; Adding divider, link, floating-point or CSR result sources to this case; Enumerating registers, operands or other M-extension operations; Repeating the operand A, operand B or XOR alu_op relations as focal checks


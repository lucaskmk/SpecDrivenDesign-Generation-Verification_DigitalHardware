## Publica — incremento 1

Behavior: A legal OP instruction leaves branch_taken deasserted.
Coverage gap: For a non-branch instruction, branch_taken is zero.
Prerequisites: A legal non-branch instruction stimulus; the suite already has an ADD stimulus.
New factor: branch_taken is zero for a non-branch instruction
Stimulus: A legal ADD operation with nonzero operands.
Support/witness path: Use the legal ADD stimulus; no additional support sequence is needed.
Public observations: branch_taken is zero.
Forbidden: Do not inspect internal signals or hierarchy.; Do not require assertions about ALU results; ADD is support, not the focal behavior.

## Publica — incremento 2

Behavior: Changing imm_i alone during a legal OP instruction must not change alu_result.
Coverage gap: OP instructions ignore imm_i
Prerequisites: A legal ADD instruction already has a passing public-port witness for its arithmetic result.
New factor: OP ignores imm_i
Stimulus: Apply the same legal ADD instruction and operand values with two distinct imm_i values, changing no other input.
Support/witness path: Use the existing ADD arithmetic case as the baseline; no additional support sequence is needed.
Public observations: Observe that alu_result remains the expected ADD result for both imm_i values.
Forbidden: Do not inspect internal signals or hierarchy, require an immediate-generator instance-count check, or add assertions unrelated to imm_i being ignored.

## Publica — incremento 3

Behavior: For an OP SUB instruction, alu_result equals rs1_data minus rs2_data modulo 2^32.
Coverage gap: OP SUB selected by the legal funct7 distinction is not yet witnessed.
Prerequisites: The passing ADD result case provides a public witness for the OP arithmetic path and the corresponding ADD selector.
New factor: SUB selection by funct7
Stimulus: Use a legal R-type SUB with distinct, non-symmetric source values so subtraction is distinguishable from addition.
Support/witness path: None; the focal behavior is directly observable through the public combinational inputs and outputs.
Public observations: Observe alu_result equal to the subtraction result. Do not assert unrelated behavior.
Forbidden: Do not inspect internal signals or hierarchy, use illegal encodings, or require additional operation coverage in this case.

## Publica — incremento 4

Behavior: An ADD result that crosses the unsigned 32-bit boundary wraps modulo 2^32.
Coverage gap: ADD wraparound modulo 2^32
Prerequisites: OP ADD result generation already has a passing public-port witness.; OP operand use already has a passing public-port witness.; Existing witnesses also cover SUB selection by funct7, OP ignoring imm_i, and branch_taken being zero for a non-branch instruction.
New factor: ADD wraparound
Stimulus: Use a legal OP ADD with operands whose mathematical sum exceeds the unsigned 32-bit range.
Support/witness path: None required.
Public observations: Observe alu_result and require the modulo-2^32 wrapped result.
Forbidden: Do not inspect internal signals or require hierarchy.; Do not claim coverage of other arithmetic operations, branch conditions, or decode defaults from this case.


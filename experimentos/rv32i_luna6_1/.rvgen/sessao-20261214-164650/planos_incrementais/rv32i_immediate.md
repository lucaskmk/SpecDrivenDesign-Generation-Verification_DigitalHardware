## Publica — incremento 1

Behavior: Changing only instr bit 0 from zero to one leaves every immediate at zero.
Coverage gap: Input bit 0 is ignored by all five immediate outputs.
Prerequisites: None; the component is combinational. The existing sign-bit case does not exercise instr bit 0 set.
New factor: instr bit 0 is ignored.
Stimulus: Drive an all-zero instruction as the support reference, then drive an instruction with only bit 0 set.
Support/witness path: Support: observe all five outputs for the all-zero instruction. Focal stimulus: set only instr bit 0 and observe all five outputs.
Public observations: All five outputs are zero for both inputs; changing only instr bit 0 does not affect them.
Forbidden: Do not inspect hierarchy or require internals. Do not use illegal-instruction status as a behavior; every input pattern is valid for this component.

## Publica — incremento 2

Behavior: Source-bit routing for instr[20].
Coverage gap: The routing of source bit instr[20] is not yet witnessed by a legal instruction pair that differs only in that bit.
Prerequisites: none
New factor: Change only the least-significant bit of an ADDI immediate.
Stimulus: Use legal ADDI source with the same destination and source registers: compare a zero immediate with an immediate whose only set bit is its least-significant bit.
Support/witness path: The zero-immediate ADDI is the support baseline. The second legal ADDI is the focal stimulus; assert only the output mappings needed to witness the instr[20] change, while checking all five outputs against the independent oracle.
Public observations: Observe imm_i, imm_s, imm_b, imm_u, and imm_j through declared ports after combinational settling. Confirm all five match the oracle for both instructions and that their differences match the specified routing of instr[20].
Forbidden: Do not inspect hierarchy or internal signals, use illegal or malformed instruction encodings, or claim coverage of other source-bit mappings from this case.

## Publica — incremento 3

Behavior: Changing instr[7] changes imm_s[0] and imm_b[11], while leaving imm_i, imm_u, imm_j, and the other bits of imm_s and imm_b unchanged.
Coverage gap: The distinct split-field routing of instr[7] to imm_s[0] and imm_b[11] has no public-port witness.
Prerequisites: No additional prerequisite is needed; all outputs are public, and both stimuli can be legal ADDI instructions.
New factor: instr[7] routing to the split S- and B-immediate fields.
Stimulus: Compare two legal ADDI instructions with identical source register and immediate fields, whose destination registers differ only in the least significant register bit.
Support/witness path: Use the two-instruction pair as the witness. Treat the destination-register change as support only; do not count register-field behavior as newly covered.
Public observations: Check all five outputs against the immediate mapping oracle for both inputs. Confirm that the only output differences are imm_s bit 0 and imm_b bit 11.
Forbidden: Do not use reserved, illegal, unallocated, or malformed instruction encodings.; Do not inspect implementation internals or claim destination-register behavior as the focal coverage.; Do not add a second focal behavior to this case.

## Publica — incremento 4

Behavior: Changing instr[12] changes imm_u[12] and imm_j[12] while leaving imm_i, imm_s, and imm_b unchanged.
Coverage gap: Routing of instr[12] into the U- and J-type immediates
Prerequisites: The existing suite checks all five outputs against expected values.; The existing suite establishes a zero-input baseline.
New factor: instr[12] routing
Stimulus: Compare two legal LUI instructions with the same destination register and upper-immediate fields except for the least-significant encoded upper-immediate bit.
Support/witness path: None required; observe the immediate outputs directly for both instructions.
Public observations: Check all five immediate outputs for each instruction.; Verify that imm_u and imm_j differ at bit 12 and that imm_i, imm_s, and imm_b do not change.
Forbidden: Do not inspect implementation internals.; Do not use illegal or malformed instruction encodings.; Do not add unrelated immediate-routing cases.


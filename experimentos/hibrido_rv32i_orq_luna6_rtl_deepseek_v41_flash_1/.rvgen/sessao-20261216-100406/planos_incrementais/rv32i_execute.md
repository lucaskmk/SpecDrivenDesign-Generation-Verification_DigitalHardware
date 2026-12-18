## Publica — incremento 1

Behavior: The three address outputs expose their corresponding encoded instruction fields.
Coverage gap: Instruction-field routing to rs1_addr, rs2_addr, and rd_addr has no asserted public-port witness.
Prerequisites: none
New factor: Instruction-field address routing.
Stimulus: Use a legal R-type ADD source instruction with distinct, nonzero rs1, rs2, and rd fields.
Support/witness path: None; the address fields are directly observable.
Public observations: rs1_addr matches the encoded rs1 field.; rs2_addr matches the encoded rs2 field.; rd_addr matches the encoded rd field.
Forbidden: Do not require internal signals or hierarchy.; Do not make unsupported or malformed encodings part of the test.; Do not claim ALU-result behavior as newly covered by this case.

## Publica — incremento 2

Behavior: LUI writes the U-type immediate to its destination with the low twelve bits zero.
Coverage gap: LUI U-type immediate result
Prerequisites: none
New factor: U-type immediate placement
Stimulus: Use a legal LUI instruction with a nonzero upper-immediate pattern containing multiple set bits.
Support/witness path: 
Public observations: rd_write is asserted.; rd_data equals the instruction's upper-immediate bits followed by twelve zero bits.
Forbidden: Do not require internal signals or hierarchy access.; Do not expand into exhaustive immediate-pattern enumeration.

## Publica — incremento 3

Behavior: The execute component asserts rd_write for a valid destination-writing instruction even when its destination is x0.
Coverage gap: Destination write-control edge: an implemented destination-writing instruction with rd=x0
Prerequisites: The smoke test provides a public rd_data witness for ADDI.; The approved ADD case checks distinct rs1_addr, rs2_addr, and rd_addr fields.; The approved LUI case checks rd_write and rd_data for a nonzero destination.
New factor: Destination x0 does not suppress rd_write.
Stimulus: A legal LUI instruction targeting x0 with a nonzero U immediate.
Support/witness path: No support sequence is needed; the instruction directly exposes rd_addr and rd_write.
Public observations: rd_addr identifies x0.; rd_write is asserted.
Forbidden: Do not inspect register-file state or require x0 storage behavior from this component.; Do not use unsupported or malformed instruction encodings.

## Publica — incremento 4

Behavior: AUIPC writes the sum of the current PC and its U-type immediate to the destination.
Coverage gap: AUIPC PC-relative result
Prerequisites: LUI provides a passing witness for U-type immediate construction.; ADDI provides a passing witness for a writeback arithmetic result.
New factor: PC-relative base addition
Stimulus: Use legal AUIPC source with a nonzero U-type immediate and a nonzero PC.
Support/witness path: The existing LUI case witnesses U-type immediate construction; the existing ADDI smoke test witnesses arithmetic writeback. No support sequence is needed.
Public observations: Check that rd_data is the sum of the current PC and the AUIPC U-type immediate.; Check that rd_write is asserted.
Forbidden: Do not inspect implementation internals.; Do not use unsupported or malformed instruction encodings.; Do not claim coverage of other U-type patterns or PC wraparound.


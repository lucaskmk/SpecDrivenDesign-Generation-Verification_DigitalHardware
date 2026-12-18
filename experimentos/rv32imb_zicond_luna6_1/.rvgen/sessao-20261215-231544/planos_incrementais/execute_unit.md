## Publica — incremento 1

Behavior: For a recognized register-writing instruction, rd_addr reflects its encoded destination.
Coverage gap: Register destination routing: rd_addr follows the instruction's encoded rd field.
Prerequisites: A legal ADDI computation has a passing public-port witness.
New factor: Destination-field routing to rd_addr.
Stimulus: Use legal ADDI scenarios that differ only in their nonzero destination field; keep the opcode, immediate, source values, PC, and memory input the same.
Support/witness path: None required.
Public observations: For each scenario, rd_addr matches the destination encoded in instr.
Forbidden: Do not inspect internal signals or hierarchy.; Do not use malformed, reserved, or unsupported instruction encodings.; Do not count ADDI result computation as new coverage.

## Publica — incremento 2

Behavior: A legal LUI instruction writes its U immediate to rd; the instruction does not store data and advances to the sequential next PC.
Coverage gap: LUI U-immediate writeback has no public-port witness.
Prerequisites: The passing ADDI case witnesses register writeback and sequential next-PC behavior.; The approved ADDI case witnesses the public output defaults for a non-memory instruction.
New factor: U-immediate writeback
Stimulus: Use one legal LUI instruction with a nonzero destination and a nontrivial upper immediate.
Support/witness path: 
Public observations: rd_addr identifies the encoded destination.; rd_write is asserted and rd_data equals the U immediate.; next_pc is sequential.; data_addr and data_write_data are zero, data_write is deasserted, and data_width is the non-memory default.
Forbidden: Do not inspect internal signals or require implementation details.; Do not add a support sequence; this behavior is directly observable through public outputs.; Do not use reserved, illegal, or malformed instruction encodings.

## Publica — incremento 3

Behavior: A recognized ADD writes the 32-bit modular sum of rs1_data and rs2_data.
Coverage gap: RV32I register-register ADD: no public-port witness shows the R-type ADD result using rs2_data.
Prerequisites: The existing ADDI witness establishes the basic arithmetic-result and register-write path.; The existing LUI witness establishes non-memory output defaults.
New factor: R-type ADD uses rs2_data as its second addend.
Stimulus: One legal register-register ADD with distinguishable source values and a nontrivial sum, using source accepted by assemble_rv32imb_zicond.
Support/witness path: None; the ADD result and its controls are directly observable on the public outputs.
Public observations: rd_addr follows the encoded destination.; rd_data equals the sum of the two supplied source values.; rd_write is asserted.; next_pc is sequential.; data_addr and data_write_data are zero, data_write is deasserted, and data_width has the non-memory default.
Forbidden: Do not inspect implementation internals.; Do not use reserved, illegal, unallocated, or malformed instruction encodings.; Do not combine this case with overflow, selector-mutation, branch, memory, or destination-routing coverage.

## Publica — incremento 4

Behavior: ORI writes the bitwise OR of rs1_data and the sign-extended immediate to rd.
Coverage gap: The OP-IMM ORI operation has no public-port witness.
Prerequisites: Passing ADDI witness establishes immediate-operation writeback and sequential next-PC behavior.; Passing ADD witness establishes register-register writeback and non-memory defaults.
New factor: Immediate bitwise OR
Stimulus: Use a legal ORI source instruction with a non-symmetric source value and an immediate that produces a distinguishable OR result.
Support/witness path: None; the ORI result is directly observable through the public outputs.
Public observations: Assert rd_addr matches the encoded destination, rd_write is asserted, and rd_data matches the OR of the source value and sign-extended immediate.; Assert next_pc is sequential; data_addr and data_write_data are zero, data_write is deasserted, and data_width is the non-memory default.
Forbidden: Do not inspect internal signals or require implementation-specific hierarchy.; Do not use illegal, reserved, unallocated, or malformed instruction encodings.; Do not add unrelated instruction classes or edge cases to this case.


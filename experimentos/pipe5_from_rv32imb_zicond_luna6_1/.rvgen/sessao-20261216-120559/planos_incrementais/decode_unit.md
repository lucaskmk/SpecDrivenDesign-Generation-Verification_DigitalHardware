## Publica — incremento 1

Behavior: All address, immediate, source-use, and load outputs are zero when valid is not exactly '1'.
Coverage gap: Validity gating when valid is not exactly '1': the current suite only observes a valid instruction.
Prerequisites: The passing suite already witnesses public decoding of a recognized load with nonzero instruction fields.
New factor: Non-'1' validity gating.
Stimulus: Keep a legal recognized load instruction with nonzero fields fixed while validity is deasserted and set to a representative unknown logic value.
Support/witness path: Use the fixed legal load only as support stimulus; do not count its valid-instruction decode as new coverage.
Public observations: For each non-'1' validity value, observe that rs1_addr, rs2_addr, rd_addr, imm_i, imm_s, uses_rs1, uses_rs2, and is_load are all zero.
Forbidden: Do not inspect implementation internals.; Do not require a clock, reset, or prior state.; Do not use illegal or malformed instruction encodings.

## Publica — incremento 2

Behavior: I-immediate packing and sign extension when the sign bit is zero and the lower eleven bits are all one.
Coverage gap: The positive-sign boundary for I-immediate sign extension is not witnessed; the passing smoke case covers a negative I-immediate.
Prerequisites: A passing witness that valid instructions expose the I-immediate; the smoke load provides this.; A passing witness for negative I-immediate sign extension; the smoke load provides this.
New factor: Positive-sign I-immediate boundary
Stimulus: Use a legal OP-IMM arithmetic instruction accepted by assemble_rv32imb_zicond, with the largest positive signed I-immediate and otherwise fixed fields.
Support/witness path: No support sequence is needed; the existing smoke load is the witness for valid decode and negative I-immediate sign extension.
Public observations: Check that imm_i's low twelve bits match the instruction's I-immediate field.; Check that imm_i's upper twenty bits are zero.
Forbidden: Do not inspect implementation internals.; Do not add other immediate boundaries or instruction classes in this case.

## Publica — incremento 3

Behavior: For ADDI with rs1 equal to x0, report rs1_addr as zero and uses_rs1 as asserted.
Coverage gap: A recognized instruction using x0 as a source must still report that source as used.
Prerequisites: Public address-field extraction is witnessed by the passing load case.; A legal ADDI stimulus is already used by the passing suite.
New factor: Using x0 as a source does not suppress uses_rs1.
Stimulus: Use a legal ADDI whose source register is x0.
Support/witness path: 
Public observations: rs1_addr is zero.; uses_rs1 is asserted.
Forbidden: Do not inspect implementation internals.; Do not use an illegal or reserved instruction encoding.; Do not require a clock, reset, or prior input state.

## Publica — incremento 4

Behavior: A legal ADD instruction is recognized as reading its second source register.
Coverage gap: Recognized two-source OP arithmetic decoding has no public-port witness asserting uses_rs2.
Prerequisites: Valid-instruction address extraction has a passing witness.; uses_rs1 has a passing witness.
New factor: uses_rs2 asserted for a recognized two-source instruction
Stimulus: A legal RV32I ADD source instruction with distinct, nonzero source-register fields.
Support/witness path: None; the ADD instruction directly exposes the source-use flags and source addresses through public ports.
Public observations: uses_rs2 is asserted.; uses_rs1 is asserted.; rs1_addr and rs2_addr report the instruction's source-register fields.
Forbidden: Do not use reserved, illegal, unallocated, or malformed encodings.; Do not require internal signals or implementation details.; Do not claim coverage of other OP selectors or instruction families from this case.


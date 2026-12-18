## Publica — incremento 1

Behavior: Validity gating
Coverage gap: A recognized instruction is suppressed when valid is low, with the specified invalid defaults.
Prerequisites: The passing ADDI result test witnesses a legal, recognized instruction with valid high.
New factor: valid low
Stimulus: Use the same legal ADDI scenario as the existing passing test, changing only valid to low.
Support/witness path: The existing ADDI result witness establishes the instruction scenario; no additional support sequence is needed.
Public observations: Assert reg_write, is_load, mem_write, redirect, and div_request are low.; Assert result, mem_addr, store_data, div_dividend, and div_divisor are zero.; Assert mem_width is the non-memory default and redirect_target is pc + 4.; Assert rd_addr still reflects the instruction's rd field.
Forbidden: Do not require internal signals or hierarchy.; Do not use an unsupported or malformed instruction encoding.; Do not change the instruction or other inputs relative to the existing ADDI scenario.

## Publica — incremento 2

Behavior: reg_write remains asserted when a recognized instruction's destination is x0.
Coverage gap: A recognized register-writing instruction with rd = x0 must still assert reg_write.
Prerequisites: The current suite witnesses valid ADDI recognition through its result.
New factor: Destination is x0.
Stimulus: A legal ADDI instruction with x0 as its destination.
Support/witness path: None required; the current valid ADDI result test supplies the recognition prerequisite.
Public observations: reg_write is asserted.; rd_addr reflects x0.
Forbidden: Do not require internal signals or register-file state.; Do not assert unrelated outputs.

## Publica — incremento 3

Behavior: A negative ADDI immediate is sign-extended before addition.
Coverage gap: ADDI with a negative immediate; sign extension of the I-immediate is not witnessed.
Prerequisites: A valid ADDI produces the expected result for a positive immediate.; A valid ADDI with rd equal to x0 still asserts reg_write.
New factor: Sign extension of a negative I-immediate.
Stimulus: Use legal ADDI source with a negative immediate and a nonzero destination; choose operands that make sign extension observable in the result.
Support/witness path: None; the focal behavior is directly observable through result.
Public observations: result equals rs1_data plus the sign-extended immediate, modulo 2^32.; reg_write is asserted.
Forbidden: Do not require internal signals or hierarchy.; Do not use an illegal or malformed instruction encoding.; Do not count the already-witnessed general ADDI result behavior as new coverage.

## Publica — incremento 4

Behavior: A valid ADDI produces its result modulo 2^32.
Coverage gap: ADDI result wraparound when the mathematical sum exceeds the unsigned 32-bit range
Prerequisites: Valid ADDI execution has a public witness.; Immediate sign extension has a public witness.
New factor: 32-bit wraparound in the ADDI result
Stimulus: Use a legal ADDI instruction accepted by assemble_rv32imb_zicond, with a positive immediate and an rs1 value near the unsigned upper boundary so their sum exceeds the 32-bit range.
Support/witness path: 
Public observations: Assert result equals the modulo-2^32 sum.; Assert reg_write and rd_addr match the ADDI.; Assert is_load, mem_write, div_request, div_signed, div_remainder, and redirect are low.; Assert mem_addr, store_data, div_dividend, and div_divisor are zero.; Assert mem_width has its non-memory default and redirect_target is pc + 4 modulo 2^32.
Forbidden: Do not use reserved, illegal, unallocated, or malformed instruction encodings.; Do not require implementation internals.; Do not add a second focal behavior such as a different opcode, selector, or control-transfer case.


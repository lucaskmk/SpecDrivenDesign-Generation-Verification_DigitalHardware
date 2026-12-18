## Publica — incremento 6

Behavior: For a legal AUIPC instruction, write the sum of the current PC and the U immediate to the destination register.
Coverage gap: AUIPC computes a register result from the current PC plus the upper immediate
Prerequisites: Public evidence already covers register-result writing and destination routing.; Public evidence already covers decoding and using an upper immediate with LUI.
New factor: PC-relative upper-immediate result
Stimulus: Use a legal AUIPC source instruction with a nonzero PC and an upper immediate chosen so the PC contribution is distinguishable from the LUI behavior.
Support/witness path: None; the AUIPC result is directly observable on the public register-result outputs.
Public observations: The destination address matches the AUIPC destination.; Register write is asserted and the result equals the current PC plus the instruction's U immediate.; No exception is raised.
Forbidden: Do not inspect or require implementation internals.; Do not count LUI or register-result routing as newly covered behavior.; Do not add another immediate arithmetic case that only repeats an existing operand-to-result relation.

## Publica — incremento 7

Behavior: Use the compressed instruction length for sequential next_pc.
Coverage gap: Compressed sequential-PC increment: a non-HINT compressed instruction advances next_pc by two bytes.
Prerequisites: A legal canonical compressed instruction stimulus.; The existing suite already witnesses four-byte sequential next_pc.
New factor: Compressed sequential-PC increment.
Stimulus: Use a legal, non-HINT compressed ADDI source instruction represented by its canonical instruction, with compressed status asserted.
Support/witness path: None; the compressed instruction itself directly witnesses the behavior.
Public observations: next_pc reflects a two-byte sequential increment from pc.
Forbidden: Do not require internal signals or state.; Do not use malformed or illegal instruction encodings.; Do not claim register-result behavior as newly covered.

## Publica — incremento 8

Behavior: A legal FENCE executes as a NOP: it advances sequentially by four bytes, raises no exception, and has no register or memory side effects.
Coverage gap: FENCE NOP behavior
Prerequisites: A 32-bit instruction's sequential next PC is already witnessed by the ADDI and other uncompressed cases.; Non-memory output defaults are already witnessed by the uncompressed arithmetic cases.
New factor: FENCE executes as a NOP.
Stimulus: Use a legal plain FENCE instruction accepted by the specified assembler.
Support/witness path: 
Public observations: No exception is raised.; next_pc advances sequentially by four bytes.; rd_write and data_write are deasserted.; rd_data, data_addr, and data_write_data are zero; data_width has the non-memory default.
Forbidden: Do not require internal signals or hierarchy.; Do not use illegal, reserved, unallocated, or malformed instruction encodings.; Do not claim FENCE.TSO or nonzero-field FENCE variants are covered by this plain-FENCE witness.

## Publica — incremento 9

Behavior: The negative I-type immediate is sign-extended before addition to rs1_data.
Coverage gap: ADDI with a negative immediate, exercising sign extension of the I-type immediate.
Prerequisites: ADDI result generation and register-write routing have passing public-port witnesses.; The current suite establishes the ordinary non-compressed sequential-PC behavior.
New factor: Sign extension of a negative I-type immediate.
Stimulus: Use a legal ADDI source instruction with a negative immediate and an rs1 value that makes the resulting rd_data distinguish sign extension from zero extension.
Support/witness path: 
Public observations: rd_data reflects addition of rs1_data and the sign-extended negative immediate.; rd_write is asserted and exception is deasserted.
Forbidden: Do not inspect implementation internals.; Do not use reserved, illegal, unallocated, or malformed instruction encodings.; Do not add a second focal behavior such as arithmetic wraparound or a control-flow case.


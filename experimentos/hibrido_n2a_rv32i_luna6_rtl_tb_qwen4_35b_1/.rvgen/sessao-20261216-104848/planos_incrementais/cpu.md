## Publica — incremento 1

Behavior: The PC advances to the next sequential instruction address when the current instruction completes.
Coverage gap: Sequential PC advancement after a supported instruction
Prerequisites: The passing reset test establishes that the public instruction address is zero while reset is asserted. No register or memory setup is needed.
New factor: Sequential PC advancement
Stimulus: A legal non-control instruction at the current PC, with the sequential successor observable through the instruction address.
Support/witness path: Support: use the existing reset-to-zero public witness to establish the starting PC. The instruction address after the current instruction completes is the public witness for this behavior.
Public observations: instr_addr is zero while reset is asserted.; After the legal instruction completes, instr_addr reports the sequential successor address.
Forbidden: Do not inspect or require internal PC or register-file signals.; Do not use an unsupported or malformed instruction encoding.; Do not claim reset behavior as newly covered.

## Publica — incremento 2

Behavior: For a legal non-store instruction, data_write is low.
Coverage gap: Non-store data_write deassertion
Prerequisites: A legal instruction can be presented at the current PC through instr_data.
New factor: Non-store data_write deassertion
Stimulus: Present a legal ADDI as the current instruction.
Support/witness path: Use the existing reset-to-zero public behavior to establish the starting instruction address; no additional support instruction is needed.
Public observations: Observe data_write is low while the ADDI is the current instruction.
Forbidden: Do not inspect internal signals or register state.; Do not assert behavior for unsupported or reserved encodings.; Do not count PC advancement as newly covered.

## Publica — incremento 3

Behavior: data_write is asserted for SB.
Coverage gap: A legal store instruction asserting data_write.
Prerequisites: Already witnessed: reset exposes instr_addr as zero.; Already witnessed: a non-control instruction advances instr_addr sequentially.; Already witnessed: ADDI leaves data_write deasserted.
New factor: Store classification asserts data_write.
Stimulus: Present a legal SB instruction using x0 for its base and store-data registers.
Support/witness path: Use the established reset-to-zero behavior to present the instruction at the current PC. No register initialization or clock edge is needed to observe this combinational behavior.
Public observations: Observe data_write asserted while the SB instruction is current.
Forbidden: Do not inspect internal signals or require implementation hierarchy.; Do not assert address, width, store-data routing, or RAM effects; they are outside this case's focal behavior.

## Publica — incremento 4

Behavior: For a legal SB using x0 as its base, data_addr reflects the nonzero S-immediate as a byte address without masking its low bits.
Coverage gap: Store effective byte-address formation from the S-immediate, including preservation of low address bits.
Prerequisites: Reset establishes PC zero and x0 reads as zero.; The passing SB case establishes store classification.
New factor: Store effective byte-address formation.
Stimulus: Present a legal SB with x0 as the base and a nonzero S-immediate whose low address bits are nonzero.
Support/witness path: Use the existing reset-to-zero behavior to establish the current PC and x0 state; use SB classification only as support. Do not count either as new coverage.
Public observations: Observe data_addr and verify it equals the effective byte address formed from x0 and the S-immediate, retaining the nonzero low bits.
Forbidden: Do not inspect internal signals or require implementation hierarchy.; Do not assert unrelated transaction properties such as width or store-data routing.; Do not use illegal or reserved instruction encodings.


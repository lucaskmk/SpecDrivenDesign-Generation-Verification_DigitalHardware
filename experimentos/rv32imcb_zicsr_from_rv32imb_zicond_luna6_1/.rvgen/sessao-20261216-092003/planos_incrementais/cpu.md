## Publica — incremento 6

Behavior: A completed compressed instruction advances the public instruction address by two bytes.
Coverage gap: Sequential PC increment by two bytes for a legal 16-bit compressed instruction.
Prerequisites: Asynchronous reset exposes the zero PC.; A completed 32-bit instruction advances the PC sequentially.
New factor: Instruction length is 16-bit compressed.
Stimulus: A legal C.NOP at the current instruction address.
Support/witness path: No additional support sequence is needed; the existing sequential-PC case establishes the 32-bit baseline.
Public observations: Observe the next instruction address through instr_addr and verify it advances by two bytes.
Forbidden: Do not inspect internal decompressor signals or require a particular canonical instruction representation.; Do not claim coverage of other compressed operations or compressed control flow.

## Publica — incremento 7

Behavior: Non-memory instructions use the word-width encoding on data_width.
Coverage gap: A non-memory instruction drives data_width as a word access.
Prerequisites: The passing suite already witnesses asynchronous reset setting instr_addr to zero and reset deassertion not advancing the PC without a clock edge.; The passing suite witnesses a 32-bit sequential PC increment and a compressed C.NOP increment.; The passing suite uses legal ADDI instructions and witnesses data_addr as zero and data_write as low for a non-store.
New factor: Non-memory data_width is the word-width encoding.
Stimulus: Present a legal ADDI as the current instruction and observe the public data_width output.
Support/witness path: None; a legal ADDI is already exercised by the passing suite.
Public observations: data_width indicates a word access for the non-memory instruction.
Forbidden: Do not inspect internal signals or component hierarchy.; Do not claim this case newly covers ADDI execution, data_addr, or data_write.; Do not use illegal, reserved, unallocated, or malformed instruction encodings.

## Publica — incremento 8

Behavior: A legal FENCE advances sequentially without trapping or writing data memory.
Coverage gap: Legal FENCE instruction treated as a non-trapping NOP
Prerequisites: Asynchronous reset establishes the initial PC.; A 32-bit sequential instruction already has a public PC-advance witness.
New factor: FENCE is treated as a non-trapping NOP.
Stimulus: Execute a legal FENCE instruction at the initial PC.
Support/witness path: None; the FENCE instruction itself is the witness.
Public observations: The public instruction address advances sequentially rather than entering the trap vector.
Forbidden: Do not inspect internal signals or require implementation hierarchy.; Do not use reserved, illegal, or malformed instruction encodings.

## Publica — incremento 9

Behavior: JAL selects its target as the next PC.
Coverage gap: A legal 32-bit JAL to its own address keeps the PC unchanged.
Prerequisites: Asynchronous reset exposes PC zero.; Sequential execution advances the PC for a 32-bit instruction.
New factor: JAL target selection
Stimulus: A legal 32-bit unconditional jump with zero offset and x0 as its destination.
Support/witness path: No support sequence is needed; use the existing reset behavior to establish the starting PC.
Public observations: instr_addr is unchanged after the jump completes.
Forbidden: Do not inspect internal signals or require implementation hierarchy.; Do not use an illegal or reserved instruction encoding.; Do not claim coverage of other jump forms, links, or branch behavior.


## Publica — incremento 1

Behavior: The public fetch address remains at the reset address while reset is asserted, including across a clock transition.
Coverage gap: A rising edge while reset is asserted must not advance the instruction address.
Prerequisites: Asynchronous reset establishes the reset address; this already has a public-port witness.
New factor: Reset inhibits PC advancement.
Stimulus: A legal sequential NOP instruction stream while reset remains asserted.
Support/witness path: Use the existing asynchronous-reset setup as support; do not count setting the fetch address to its reset value as new coverage.
Public observations: instr_addr remains at the reset address while reset is asserted.
Forbidden: Do not inspect PC or any other internal signal.; Do not claim evidence for reset-time store suppression or reset during execution.

## Publica — incremento 2

Behavior: The fetch address remains at zero until a rising edge after reset is deasserted; then sequential fetching advances.
Coverage gap: Startup after reset deassertion: deasserting reset alone leaves the fetch address unchanged, and execution begins on a subsequent rising edge.
Prerequisites: Reset establishes the fetch address at zero; this already has a public-port witness.; A legal sequential instruction stream supplies fetch responses.
New factor: Execution begins on a rising edge after reset deassertion.
Stimulus: Startup with reset released and a legal sequential NOP fetch stream.
Support/witness path: Use reset to establish the starting address and the NOP stream only as fetch support; do not count reset behavior or NOP execution as newly covered.
Public observations: instr_addr remains 0x00000000 upon reset deassertion alone.; After the next rising edge, instr_addr reflects sequential progress.
Forbidden: Do not inspect or require internal signals.; Do not assert register-file, memory, or other ISA behavior as newly covered.; Do not use illegal or reserved instruction encodings.

## Publica — incremento 3

Behavior: A valid SW presents a word-store transaction in MEM.
Coverage gap: A valid word-store transaction has no public-port witness.
Prerequisites: Reset and startup behavior has passing witnesses.; Sequential instruction fetch has a passing witness.
New factor: Word-store transaction
Stimulus: Execute a legal word store using x0 as both the base and store-data source, with a nonzero displacement.
Support/witness path: After reset, provide the store instruction through the asynchronous instruction interface and observe its MEM-stage transaction. The reset and fetch behavior is support only; assert only the store transaction.
Public observations: data_write is asserted for the valid store transaction.; data_width identifies a word transaction.; data_addr preserves the effective byte address.; data_write_data is the unshifted store value.
Forbidden: Do not inspect internal pipeline, decode, forwarding, or memory-stage signals.; Do not claim coverage of other store widths, forwarding, or load behavior.


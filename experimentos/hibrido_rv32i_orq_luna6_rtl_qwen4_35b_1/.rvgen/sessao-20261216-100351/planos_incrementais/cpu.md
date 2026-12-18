## Publica — incremento 1

Behavior: Reset forces data_write low, including for a store instruction.
Coverage gap: A store presented while reset is asserted is suppressed.
Prerequisites: The existing asynchronous-reset test establishes that reset immediately places instr_addr at zero.
New factor: Store suppression during reset.
Stimulus: While asynchronous reset is asserted, present a legal store instruction at the current instruction address.
Support/witness path: No support sequence is needed; use the public instruction input while reset is asserted.
Public observations: Observe data_write is low.
Forbidden: Do not inspect internal signals or hierarchy.; Do not require checks of register contents, data address, data width, or write data.; Do not count reset PC behavior as new coverage.

## Publica — incremento 2

Behavior: During reset, the data bus presents its defined idle values even when the instruction input is a store.
Coverage gap: Reset-time idle data-bus defaults beyond store suppression
Prerequisites: Asynchronous reset places the PC at zero.; A store presented during reset is suppressed.
New factor: Reset-time idle data-bus defaults
Stimulus: Present a legal store instruction while reset is asserted.
Support/witness path: Use the existing reset setup and store stimulus as support; observe the data-bus outputs for this case.
Public observations: data_write is low.; data_addr is zero.; data_width is the word-width default.; data_write_data is zero.
Forbidden: Do not inspect internal signals or register state.; Do not assert instruction execution or memory-write effects beyond the public bus values needed for this behavior.

## Publica — incremento 3

Behavior: After a non-control-flow instruction completes, the next instruction address is the current PC plus four.
Coverage gap: Sequential PC advancement for a non-control-flow instruction
Prerequisites: Asynchronous reset establishes the current PC at zero; this has a passing public-port witness.
New factor: Sequential PC advancement by four
Stimulus: Present one legal RV32I instruction with no control-flow effect at the reset PC.
Support/witness path: Use reset to establish the starting PC, then provide the legal instruction through instr_data. Treat reset setup as support, not newly covered behavior.
Public observations: Observe instr_addr advance to the sequential instruction address after the instruction completes.
Forbidden: Do not inspect hierarchy or require internal signals.; Do not assert additional architectural effects as coverage from this case.; Do not use reserved, illegal, unallocated, or malformed instruction encodings.

## Publica — incremento 4

Behavior: During ordinary execution of a non-store instruction, data_write is low.
Coverage gap: A non-store instruction with reset deasserted has no public-port witness that data_write is low.
Prerequisites: The suite already witnesses reset establishing PC zero.; The suite already executes a legal non-control instruction after reset deassertion.
New factor: Non-store write suppression outside reset.
Stimulus: Execute a legal non-memory arithmetic instruction while reset is deasserted.
Support/witness path: Use the established reset-to-PC-zero setup, then present the arithmetic instruction during ordinary execution. Treat reset and instruction sequencing as support, not as newly covered behavior.
Public observations: Observe data_write low during the non-store instruction cycle.
Forbidden: Do not inspect or require internal signals or hierarchy.; Do not claim coverage of other idle-bus outputs, register results, or additional instruction classes from this case.


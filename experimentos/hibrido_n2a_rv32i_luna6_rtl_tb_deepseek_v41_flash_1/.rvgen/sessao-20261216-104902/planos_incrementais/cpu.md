## Publica — incremento 1

Behavior: The PC advances by four after each completed sequential instruction.
Coverage gap: Sequential PC advancement by four for non-control-flow instructions
Prerequisites: Asynchronous reset establishes instr_addr at zero; this has a passing public-port witness.
New factor: Sequential PC advancement
Stimulus: A post-reset sequence of legal, non-writing no-op instructions.
Support/witness path: Use the already-witnessed asynchronous reset behavior to establish the starting PC; the no-op instructions are support for observing sequential advancement.
Public observations: instr_addr starts at zero after reset.; instr_addr advances by four between successive completed instructions.
Forbidden: Do not inspect internal PC or other hierarchy signals.; Do not assert register or memory behavior as newly covered.

## Publica — incremento 2

Behavior: A write targeting x0 is ignored, so a subsequent read of x0 still yields zero.
Coverage gap: The x0 write-ignore edge case lacks a public-port witness.
Prerequisites: Asynchronous reset returns the PC to zero.; Sequential instructions advance the PC by four.
New factor: Ignoring a write to x0.
Stimulus: Use a legal instruction sequence that attempts to write a nonzero value to x0, then uses x0 as the source of a store.
Support/witness path: The store is a support operation that exposes the value read from x0 on the public data bus; do not count store semantics as newly covered.
Public observations: The store cycle asserts data_write.; During that cycle, data_write_data is zero.
Forbidden: Do not inspect registers or other internal signals.; Do not claim store address, width, or memory-commit behavior as covered.; Do not enumerate register indices or require additional cases.

## Publica — incremento 3

Behavior: For a non-store instruction, data_write is 0.
Coverage gap: A legal non-store instruction leaves data_write deasserted.
Prerequisites: None; reset-to-zero and legal instruction execution already have public-port witnesses.
New factor: Non-store write-enable deassertion.
Stimulus: Present a legal arithmetic non-store instruction, such as an ADDI using x0 operands.
Support/witness path: None; the behavior is directly observable on the public data_write port.
Public observations: Observe data_write = 0 while the non-store instruction is presented.
Forbidden: Do not inspect internal signals or hierarchy, or make assertions about other data-bus defaults, register results, or PC behavior.

## Publica — incremento 4

Behavior: An SB instruction selects byte access width.
Coverage gap: Byte-store width selection: a legal SB instruction has no passing public-port witness for the byte-width selector.
Prerequisites: The suite demonstrates that x0 reads as zero.; The suite demonstrates a legal store cycle.
New factor: Byte-store width selection.
Stimulus: Execute a legal byte store using x0 as both base and source, and observe the width selector during that instruction.
Support/witness path: No additional support sequence is needed; x0 supplies known operands, and the existing suite provides a store-cycle witness. Do not count those behaviors as newly covered.
Public observations: During the SB instruction, data_width indicates byte access.
Forbidden: Do not access implementation internals.; Do not use illegal or unsupported instruction encodings.; Do not claim coverage for other store widths, effective-address formation, or nonzero store-data routing.


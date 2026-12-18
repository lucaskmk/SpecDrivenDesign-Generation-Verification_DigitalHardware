## Publica — incremento 1

Behavior: A supported non-control-flow instruction advances the PC to the next sequential instruction address.
Coverage gap: Sequential PC advancement by four for a non-control-flow instruction
Prerequisites: The existing reset witness establishes the starting PC.; The external instruction input can provide a legal RV32I instruction.
New factor: Sequential PC advancement by four
Stimulus: A legal ADDI that writes zero to x0 at the reset PC, with the next fetch address being its sequential successor.
Support/witness path: Use the existing reset-to-zero scenario only to establish the starting PC; do not count reset behavior as newly covered.
Public observations: Observe instr_addr at the current instruction address and at the sequential successor.
Forbidden: Do not inspect or require internal signals or hierarchy.; Do not add register-file, ALU, or other behaviors as focal claims.; Do not use illegal or malformed instruction encodings.

## Publica — incremento 2

Behavior: While reset is active, a supported store does not assert data_write and the data bus has the specified reset defaults.
Coverage gap: Reset-time data-bus defaults and suppression of a store
Prerequisites: Reset is active; the existing reset-PC witness establishes this state.; The store stimulus is legal RV32I source accepted by assemble_rv32i.
New factor: Reset suppresses store bus activity.
Stimulus: Present a supported store instruction while asynchronous reset is active.
Support/witness path: No support sequence is needed. Use the store only to expose reset suppression; do not count store execution as covered.
Public observations: data_write remains deasserted.; data_addr and data_write_data are zero.; data_width is the reset default.
Forbidden: Do not inspect hierarchy or require internal signals.; Do not use illegal, reserved, or malformed instruction encodings.; Do not claim normal store execution or additional instruction classes as covered.

## Publica — incremento 3

Behavior: A legal JAL updates the PC to PC + J on the rising edge.
Coverage gap: JAL direct-target PC selection to a non-sequential address
Prerequisites: The passing reset case establishes the starting PC.; The passing sequential case establishes current-PC and edge-update behavior.
New factor: JAL direct-target PC selection
Stimulus: Execute a legal JAL with destination x0 and an aligned forward target distinct from the sequential address.
Support/witness path: Use reset to establish the starting PC as support. No register setup is needed; do not count reset or link-register behavior as newly covered.
Public observations: instr_addr exposes the JAL address before its completing rising edge.; instr_addr exposes the direct target after that edge.
Forbidden: Do not inspect internal PC, register-file, or control signals.; Do not claim JAL link-writeback coverage.; Do not use illegal or malformed instruction encodings.

## Publica — incremento 4

Behavior: A supported non-memory instruction drives the default data-bus outputs.
Coverage gap: Default data-bus outputs for a supported non-memory instruction outside reset
Prerequisites: None beyond the passing reset and sequential-instruction witnesses.
New factor: Non-memory data-bus defaults outside reset
Stimulus: Execute a legal non-memory instruction outside reset and observe the data-bus outputs during its instruction cycle.
Support/witness path: No support sequence is needed; the existing sequential-instruction case establishes execution of a legal non-control instruction.
Public observations: Require data_write to be deasserted, data_addr and data_write_data to be zero, and data_width to indicate a word.
Forbidden: Do not inspect internal signals or assert an ALU result, register value, or behavior already covered by the reset-time bus-default case.


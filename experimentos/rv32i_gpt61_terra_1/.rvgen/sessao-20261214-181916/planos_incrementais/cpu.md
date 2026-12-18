## Publica — incremento 1

Behavior: A non-control instruction advances the PC by four when committed.
Coverage gap: Sequential PC advancement for a non-control instruction
Prerequisites: The current suite witnesses the PC becoming zero after asynchronous reset assertion.
New factor: Sequential PC advancement
Stimulus: An ADDI instruction using the zero register as both source and destination.
Support/witness path: Use asynchronous reset to establish the initial PC and supply the instruction through instr_data. No support transaction is needed.
Public observations: After the instruction commits on a rising edge, instr_addr is four bytes beyond the reset PC.
Forbidden: Observing internal signals or registers; Counting reset or ADDI result semantics as newly covered; Adding unrelated timing, arithmetic, or memory assertions

## Publica — incremento 2

Behavior: A recognized non-store instruction presents data_write low.
Coverage gap: Store-enable suppression for a recognized non-store instruction
Prerequisites: The smoke test observes the reset PC at zero, but does not establish that it was nonzero before reset.; The approved case witnesses sequential PC advancement for ADDI.; Neither passing case observes data_write.
New factor: Non-store write suppression
Stimulus: A legal ADDI targeting the zero register with reset inactive.
Support/witness path: Apply reset to establish a known starting state; reset is support, not newly covered behavior.
Public observations: With the instruction and inputs settled, data_write is low.
Forbidden: Do not inspect internal signals or require a particular implementation hierarchy.; Do not count register writeback, store behavior, or reset of a previously nonzero PC as newly covered.

## Publica — incremento 3

Behavior: A recognized store presents an enabled write transaction outside reset.
Coverage gap: A store instruction asserting data_write.
Prerequisites: The passing suite observes the reset PC, sequential PC advancement for ADDI, and deasserted data_write for ADDI.; Reset and a settled instruction input provide the required setup.
New factor: Store write enable
Stimulus: An aligned word store using the zero register as both base and payload, with zero displacement.
Support/witness path: Reset is setup only; the store's public write-enable output directly witnesses the focal behavior.
Public observations: data_write is asserted while the store is presented outside reset.
Forbidden: Accessing internal signals or requiring a memory implementation.; Counting reset setup or other store outputs as newly covered behavior.; Using illegal or malformed instruction encodings.

## Publica — incremento 4

Behavior: An asserted reset suppresses the write enable even when a store is selected.
Coverage gap: Store-enable suppression during reset
Prerequisites: The suite observes the reset PC, sequential PC advancement, a non-store with write enable low, and a word store with write enable high.; The suite does not assert the store write-enable output while reset is active.
New factor: Reset suppression of store enable
Stimulus: A legal word store using the zero register as both base and payload, with reset asserted and the other inputs stable.
Support/witness path: No support sequence is needed; observe the selected store directly through the public data bus.
Public observations: data_write is low while reset is asserted.
Forbidden: Accessing internal signals or requiring a particular implementation hierarchy.; Treating unasserted outputs or support behavior as newly covered.; Using illegal or reserved instruction encodings.


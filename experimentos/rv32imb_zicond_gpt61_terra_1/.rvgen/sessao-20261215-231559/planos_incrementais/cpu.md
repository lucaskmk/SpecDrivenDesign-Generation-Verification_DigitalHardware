## Publica — incremento 1

Behavior: An asserted reset suppresses the public store request.
Coverage gap: Store-request suppression while asynchronous reset is asserted
Prerequisites: The existing test witnesses the reset PC value through instr_addr.; No existing test witnesses store suppression during reset.
New factor: Store suppression during reset
Stimulus: A legal word-store instruction supplied while reset is asserted.
Support/witness path: None; data_write directly exposes the focal behavior.
Public observations: After combinational settling, data_write is 0 while reset is asserted.
Forbidden: Inspecting internal signals or hierarchy; Requiring values on data_addr, data_width, or data_write_data during reset; Counting reset register contents or edge-priority behavior as covered

## Publica — incremento 2

Behavior: A sequential instruction advances the PC by one instruction.
Coverage gap: Sequential PC advancement outside reset.
Prerequisites: The smoke test observes PC zero while reset is asserted.; The approved case observes store-request suppression during reset.; Neither case witnesses execution outside reset.
New factor: Sequential PC advancement
Stimulus: A legal non-control RV32I instruction at the reset PC with reset deasserted.
Support/witness path: Use reset to establish the starting PC. Supply the instruction through instr_data; no register-result witness is needed.
Public observations: Before execution, instr_addr is zero.; After one committing rising edge, instr_addr is four.
Forbidden: Do not observe internal signals or require a particular implementation hierarchy.; Do not count the support reset as new coverage.; Do not add assertions about register results or unrelated bus values.

## Publica — incremento 3

Behavior: A legal store presented while reset is inactive asserts data_write.
Coverage gap: Store routing: asserting a store request outside reset.
Prerequisites: PC zero during reset has a public-port witness.; Store request suppression during reset has a public-port witness.; Reset deassertion and sequential PC advancement have public-port witnesses.
New factor: Store write-enable outside reset
Stimulus: A legal word store using the zero register for both base and source, with reset inactive.
Support/witness path: Reset establishes known state; data_write directly exposes the focal behavior without executing a support instruction.
Public observations: After combinational settling, data_write is asserted.
Forbidden: Do not inspect internal signals or hierarchy.; Do not require a memory update or assert store address, width, or data as part of this case.; Do not use illegal or malformed instructions.

## Publica — incremento 4

Behavior: A current ADDI instruction must not request a data write.
Coverage gap: Store-request suppression for a non-store instruction outside reset.
Prerequisites: The suite witnesses an asserted store request outside reset.; The suite witnesses store-request suppression during reset.; The suite executes a legal ADDI for sequential PC advancement.
New factor: Non-store write-enable suppression outside reset.
Stimulus: A legal ADDI instruction outside reset.
Support/witness path: Use reset only to establish a known starting state; no register-result witness transaction is needed.
Public observations: After combinational settling, data_write is 0 while ADDI is current and rst is low.
Forbidden: Do not inspect internal signals or require a particular implementation hierarchy.; Do not assert values for buses whose meanings do not apply to ADDI.; Do not count the support reset as new coverage.


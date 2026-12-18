## Publica — incremento 1

Behavior: Deasserting reset does not itself advance the PC.
Coverage gap: PC remains at the reset address when reset is deasserted before an instruction completes
Prerequisites: The existing passing test witnesses that asserting reset asynchronously sets the public instr_addr to zero.
New factor: No PC advance on reset deassertion
Stimulus: Reset deassertion while the PC is at the reset address, before any instruction completes.
Support/witness path: Use the existing asynchronous-reset scenario to establish the reset address, then observe the public instruction address after reset deassertion without an intervening instruction completion. Treat reset assertion only as support, not as newly covered behavior.
Public observations: instr_addr is zero after reset deassertion.
Forbidden: Do not inspect internal PC or dependency signals.; Do not use an illegal or reserved instruction encoding.

## Publica — incremento 2

Behavior: The current instruction advances the PC to the next sequential instruction on a rising edge.
Coverage gap: Sequential PC advancement after a legal instruction that does not redirect control flow.
Prerequisites: Concrete public witnesses already exist for asynchronous reset setting instr_addr to zero and for reset deassertion without a clock edge leaving instr_addr unchanged.; A legal non-control instruction can be supplied through instr_data.
New factor: Synchronous sequential-PC increment.
Stimulus: A legal non-control instruction supplied while the PC is at its reset-established address.
Support/witness path: Use the already-witnessed reset to establish the starting PC; supply the legal instruction through instr_data and observe instr_addr after a rising edge. Treat instruction execution only as support, not as newly covered operation behavior.
Public observations: instr_addr exposes the reset-established current PC before execution.; instr_addr exposes the sequential successor address after the instruction completes.
Forbidden: Do not inspect or require internal PC, register-file, execute-unit, or selector signals.; Do not use illegal, reserved, unallocated, or malformed instruction encodings.; Do not claim coverage of the supplied instruction's result or other operation behavior.

## Publica — incremento 3

Behavior: For a non-memory instruction, data_addr is zero.
Coverage gap: A non-memory instruction produces a zero data_addr.
Prerequisites: The current suite establishes reset and sequential instruction execution.; No register initialization or additional control-flow behavior is needed.
New factor: Zero effective-address output for a non-memory instruction.
Stimulus: Fetch a legal ADDI instruction and observe the data address while it is the current instruction.
Support/witness path: None; the behavior is directly observable on data_addr.
Public observations: data_addr is zero.
Forbidden: Do not inspect internal signals or require a particular implementation decomposition.; Do not assert unrelated bus outputs, register results, or PC behavior as new coverage.; Do not use illegal, reserved, or malformed instruction encodings.

## Publica — incremento 4

Behavior: A recognized non-store instruction drives data_write low.
Coverage gap: A recognized non-store instruction deasserts data_write; the passing suite has no public-port assertion for this behavior.
Prerequisites: Asynchronous reset places the current instruction address at zero.; A legal ADDI instruction is already represented in the passing suite.
New factor: Non-store data_write deassertion.
Stimulus: Present a legal ADDI instruction as the current instruction.
Support/witness path: None; the focal instruction directly provides the public witness.
Public observations: Observe that data_write is low.
Forbidden: Do not inspect internal signals or hierarchy.; Do not assert unrelated bus outputs or architectural effects.; Do not use reserved, illegal, unallocated, or malformed instruction encodings.


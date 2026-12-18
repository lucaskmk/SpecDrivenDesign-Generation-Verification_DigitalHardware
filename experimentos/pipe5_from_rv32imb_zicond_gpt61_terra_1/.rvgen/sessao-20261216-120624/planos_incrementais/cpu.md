## Publica — incremento 1

Behavior: The IF PC advances by one instruction on an unstalled rising edge.
Coverage gap: Unstalled sequential instruction fetch
Prerequisites: The current suite witnesses the reset PC through instr_addr.
New factor: Sequential PC advancement
Stimulus: A straight-line stream of legal no-effect instructions without hazards or redirects.
Support/witness path: Use the established reset state and supply legal no-effect instructions through the public instruction interface. The PC is directly observable; no store witness is needed.
Public observations: After reset is released, instr_addr advances by four bytes on each unstalled rising edge.
Forbidden: Do not inspect internal signals or require a particular internal structure.; Do not treat the support instructions as evidence for additional behaviors.; Do not use unsupported or malformed instruction encodings.

## Publica — incremento 2

Behavior: Deasserting reset alone does not advance the IF PC.
Coverage gap: IF PC stability on reset deassertion before a rising edge
Prerequisites: The passing reset smoke test witnesses the reset PC through instr_addr.; The passing sequential-fetch case witnesses unstalled PC advancement after rising edges.
New factor: Reset deassertion without a rising edge
Stimulus: An initialized CPU with reset deasserted while fetch inputs remain stable.
Support/witness path: Use reset to establish the known IF PC; observe the public fetch address before and after deassertion.
Public observations: instr_addr remains at the reset PC after reset is deasserted and before any rising edge.
Forbidden: Inspecting internal signals; Counting support behavior as new coverage; Using unsupported instruction encodings; Assuming behavior of unrelated output ports

## Publica — incremento 3

Behavior: A falling clock edge does not advance the fetch PC.
Coverage gap: IF PC stability across a falling clock edge during execution
Prerequisites: The smoke test witnesses an asynchronously reset PC.; The sequential-fetch test witnesses rising-edge PC advancement.; The deassertion test witnesses no PC advancement on reset deassertion before a rising edge.
New factor: Falling-edge PC stability
Stimulus: Unstalled sequential execution of legal no-operation instructions with a nonzero fetch address.
Support/witness path: Use reset and the already-witnessed sequential fetch progression to establish a nonzero fetch address. No store or register observation is needed.
Public observations: Check that instr_addr is unchanged across a falling clock edge while reset is inactive and inputs are stable.
Forbidden: Do not inspect internal signals or infer internal pipeline state.; Do not count the support sequence as new coverage.; Do not claim that this PC observation proves stability of all architectural state.

## Publica — incremento 4

Behavior: Asynchronous reset suppresses the external write request without waiting for a clock edge.
Coverage gap: The public data_write output has not been checked while reset is asserted.
Prerequisites: The passing suite already witnesses reset PC, sequential fetch, no PC advance on reset deassertion, and PC stability across a falling edge.
New factor: Write-enable suppression during reset
Stimulus: An asserted asynchronous reset with a legal no-operation instruction and benign data input.
Support/witness path: None; data_write is directly observable.
Public observations: After reset settles, check that data_write is low without requiring a clock edge.
Forbidden: Do not inspect internal signals, assume a pending store, or claim evidence for cancellation of a store or division.


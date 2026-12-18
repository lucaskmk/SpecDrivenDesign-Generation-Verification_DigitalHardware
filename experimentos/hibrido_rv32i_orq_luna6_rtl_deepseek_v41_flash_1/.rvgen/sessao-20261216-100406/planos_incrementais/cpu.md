## Publica — incremento 1

Behavior: When reset is deasserted, completing a sequential instruction advances the current PC to PC + 4.
Coverage gap: Sequential PC advance by four after an instruction completes
Prerequisites: The passing suite establishes that instr_addr is zero while reset is asserted.
New factor: Sequential PC advance
Stimulus: A legal sequential instruction at the reset-established current PC.
Support/witness path: Use the existing reset behavior to establish the starting PC; the instruction is the focal stimulus, not additional coverage.
Public observations: instr_addr exposes the current PC.; After the instruction completes, instr_addr exposes the next sequential address.
Forbidden: Do not observe or require internal signals or hierarchy.; Do not make unsupported-encoding behavior part of this case.; Do not add branch, jump, register-result, or memory-operation coverage to this case.

## Publica — incremento 2

Behavior: Asserting reset asynchronously clears a nonzero PC immediately, without waiting for a clock transition.
Coverage gap: Asynchronous reset asserted while the clock is high after the PC has advanced from zero
Prerequisites: The existing sequential-advance case establishes that the PC can become nonzero.
New factor: Asynchronous reset assertion while the clock is high
Stimulus: Establish a nonzero PC using sequential execution, then assert reset while the clock is high.
Support/witness path: Use the existing sequential-instruction PC-advance scenario as support to establish a nonzero PC; it is not newly covered.
Public observations: Observe instr_addr at the nonzero PC before reset.; Observe instr_addr return to zero immediately after reset assertion, before any clock transition.
Forbidden: Do not inspect internal signals or register-file state.; Do not add assertions unrelated to the reset behavior being witnessed.

## Publica — incremento 3

Behavior: Asynchronous reset sets the PC to zero without a clock edge.
Coverage gap: Asynchronous reset clearing a previously nonzero PC while the clock is low; the current suite checks low-phase reset only when the PC is already zero.
Prerequisites: Sequential PC advance is already witnessed.
New factor: Reset assertion during the low clock phase.
Stimulus: A legal ADDI-based sequential advance establishes a nonzero PC, followed by asynchronous reset assertion during the low clock phase.
Support/witness path: Use the existing legal ADDI sequential-advance scenario only to establish a nonzero PC. Treat that advance as support, not new coverage.
Public observations: Observe instr_addr is nonzero before reset assertion.; Observe instr_addr becomes zero immediately after reset assertion, without a clock edge.
Forbidden: Do not inspect register-file or execution-block internals.; Do not claim register reset coverage from this case.; Do not add other instruction classes or assert unrelated outputs.

## Publica — incremento 4

Behavior: A legal JAL updates the current instruction address to PC plus its displacement.
Coverage gap: JAL target selection
Prerequisites: Asynchronous reset establishes the current instruction address at zero.; Sequential instruction completion advances the current instruction address.
New factor: JAL target selection
Stimulus: A legal JAL with x0 as the destination and a nonzero forward displacement whose target differs from sequential fall-through.
Support/witness path: Use the existing reset and sequential-PC cases as support; observe the JAL result through instr_addr. Do not count the support behaviors as newly covered.
Public observations: instr_addr reflects the current PC before the JAL completes.; instr_addr reflects the JAL target afterward.
Forbidden: Do not inspect internal signals or require implementation hierarchy.; Do not claim evidence for the JAL link value, JALR, or branches.; Do not add unsupported or malformed instruction encodings.


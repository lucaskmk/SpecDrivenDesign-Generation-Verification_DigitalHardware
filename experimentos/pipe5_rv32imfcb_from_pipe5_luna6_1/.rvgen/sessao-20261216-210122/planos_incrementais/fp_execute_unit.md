## Publica — incremento 1

Behavior: When valid is low, the component produces neutral outputs even when the instruction and operands would otherwise produce a legal result.
Coverage gap: Valid-low neutral behavior for an owned instruction
Prerequisites: A legal FMV.X.W with valid high and FP enabled already has a passing public-port witness.
New factor: valid-low neutralization
Stimulus: Use the same legal FMV.X.W scenario as the passing witness, but with valid low.
Support/witness path: The existing valid-high FMV.X.W case establishes that this instruction and its supplied inputs produce a non-neutral legal result. Treat that as support only; the new case focuses on valid-low neutralization.
Public observations: result is zero; writes_fp and writes_x are low; rd_addr is zero; flags are zero and flags_valid is low; illegal is low
Forbidden: Do not require internal signals or hierarchy.; Do not claim valid-low behavior is covered for every owned instruction class.; Do not make claims about malformed encodings or other instruction classes.

## Publica — incremento 2

Behavior: For a valid, legal owned instruction, disabling FP support asserts illegal and zeros result, write controls, destination, flags, and flags_valid.
Coverage gap: An owned legal FP instruction executed with fs_enabled low must report illegal and suppress all effects.
Prerequisites: A public-port witness that the instruction is legal and produces its enabled result; the current FMV.X.W smoke test provides this.
New factor: FP-disabled legality response
Stimulus: Use the same legal FMV.X.W source and operands as the passing enabled case, with FP disabled.
Support/witness path: The current FMV.X.W smoke test is the enabled reference. The approved valid-low case establishes neutral behavior for valid low; neither support behavior is counted as newly covered.
Public observations: illegal is asserted.; result, writes_fp, writes_x, rd_addr, flags, and flags_valid are all zero.
Forbidden: Do not inspect or require internal signals or hierarchy.; Do not use malformed or reserved instruction encodings.

## Publica — incremento 3

Behavior: FMV.W.X copies the integer source bits unchanged to the FP result and selects the FP write control.
Coverage gap: FMV.W.X source selection and FP-destination routing
Prerequisites: A legal, enabled FP instruction produces a checked public result and destination control.; The suite checks neutral outputs when valid is low and effects are suppressed when FP is disabled.
New factor: Integer-to-FP bit-preserving routing
Stimulus: Use a legal FMV.W.X instruction with a nonzero FP destination and an integer source pattern that distinguishes the x_rs1_data input from the FP source inputs.
Support/witness path: None required.
Public observations: result equals x_rs1_data bit-for-bit.; writes_fp is asserted and writes_x is deasserted.; rd_addr identifies the encoded FP destination.; flags and flags_valid are zero, and illegal is deasserted.
Forbidden: Do not require internal signals or hierarchy.; Do not add the f0 destination edge to this case.; Do not use malformed or reserved instruction encodings.; Do not require exhaustive pattern enumeration.

## Publica — incremento 4

Behavior: Instructions outside fp_execute_unit's responsibility produce neutral outputs without asserting illegal.
Coverage gap: Neutral response to a valid legal non-FP instruction
Prerequisites: A valid, enabled owned instruction has a passing public-port witness.; The suite checks all public outputs for neutral and suppressed-effect responses.
New factor: Neutral response to a valid instruction outside the unit's responsibility
Stimulus: Present a legal base-integer ADDI instruction with valid asserted and FP enabled.
Support/witness path: None; the neutral response is directly observable at the public outputs.
Public observations: result is zero.; writes_fp and writes_x are low.; rd_addr is zero.; flags are zero and flags_valid is low.; illegal is low.
Forbidden: Do not use an illegal, reserved, unallocated, or malformed instruction encoding.; Do not require internal signals or hierarchy.


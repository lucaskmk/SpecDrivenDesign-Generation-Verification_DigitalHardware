## Publica — incremento 1

Behavior: When valid is low, data_addr, data_width, data_write_data, and load_result are zero, and data_write is low regardless of the other inputs.
Coverage gap: Inactive-output suppression when valid is low
Prerequisites: none
New factor: Validity gating
Stimulus: Present an invalid input with the other controls and data set to values that would otherwise describe an active operation.
Support/witness path: None required.
Public observations: data_addr is zero.; data_width is zero.; data_write_data is zero.; load_result is zero.; data_write is low.
Forbidden: Do not inspect or require implementation internals.; Do not require exhaustive variation of every other input.

## Publica — incremento 2

Behavior: For a valid instruction, data_addr equals mem_addr_in exactly.
Coverage gap: Valid address routing: data_addr must pass through the complete input address, including its low bits.
Prerequisites: A valid input scenario has a passing witness in the signed-byte-load test.
New factor: Full address pass-through for a valid instruction.
Stimulus: Use a valid, well-formed memory-operation scenario with an address that has nonzero high bits and low bits different from the existing load witness. Assert only that data_addr matches the complete input address.
Support/witness path: 
Public observations: data_addr equals mem_addr_in, including both least-significant bits.
Forbidden: Do not require internal signals or hierarchy.; Do not assert load-result, store, or other behavior as additional coverage in this case.; Do not use instruction encodings without a legal assembly witness.

## Publica — incremento 3

Behavior: For a valid instruction that is not a load, load_result equals alu_result_in.
Coverage gap: Valid non-load ALU-result routing
Prerequisites: Invalid-output suppression has a public-port witness.; Valid address pass-through has a public-port witness.; A signed byte load has a public-port witness.
New factor: Non-load ALU-result routing
Stimulus: Present a valid non-load, non-store instruction class and vary the ALU result while holding the other inputs fixed.
Support/witness path: 
Public observations: Observe that load_result follows alu_result_in.
Forbidden: Do not inspect implementation internals.; Do not assert unrelated output behavior as additional coverage.

## Publica — incremento 4

Behavior: A valid, well-formed word load returns all bits of data_read_data unchanged.
Coverage gap: LW word-load behavior: return the complete supplied read word.
Prerequisites: The existing signed-byte-load case witnesses a valid load path.; The matching word width and LW selector are required for this load class.
New factor: Whole-word load result routing.
Stimulus: A legal LW source scenario with a valid load, matching word width, and a read word whose byte lanes are distinct.
Support/witness path: None; the existing valid signed-byte-load case supplies the prerequisite valid-load witness.
Public observations: load_result equals the complete supplied data_read_data word.
Forbidden: Do not require or inspect implementation internals.; Do not assert unrelated outputs or add another byte-lane selection case.


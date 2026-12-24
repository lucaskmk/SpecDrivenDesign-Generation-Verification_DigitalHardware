## Publica — incremento 1

Behavior: data_write_data equals the full mem_store_value, even for a narrow store encoding at a nonzero byte offset.
Coverage gap: Store pass-through (Test strategy section 3): the current suite has no witness that data_write_data carries all 32 bits of mem_store_value unchanged, with no lane shifting, replication or masking. Its only test drives a zero store value and checks only load_result.
Prerequisites: Only the ability to drive all public inputs and observe a settled combinational output, which the passing LB test already demonstrates. No state, clock, reset or prior behavior is needed.
New factor: Unmodified store-data pass-through.
Stimulus: One scenario with a byte-size store encoding at a nonzero address offset. The store value has four distinct, nonzero bytes, and the read data is a clearly different word, so lane shifting, byte replication, upper-bit masking or a swap between the load and store sources would each be visible. All six inputs are driven with defined values.
Support/witness path: None needed. The focal behavior is directly observable on data_write_data after combinational settling.
Public observations: data_write_data matches the driven mem_store_value in all 32 bit positions and holds only binary values.
Forbidden: No internal signal access, clock or reset. No exhaustive funct3 or offset sweeps and no walking-bit patterns in this case. Do not count data_width, ex_misaligned or load_result as newly covered. Do not repeat the LB sign-extension relation.

## Publica — incremento 2

Behavior: data_width reports the access size encoded in the low bits of mem_funct3.
Coverage gap: MEM-side width decode has no witness: no passing test asserts that data_width follows mem_funct3 bits 1:0. A non-byte access size is needed so the result cannot be confused with an all-zero output.
Prerequisites: Combinational settling and driving every public input with defined values, both already witnessed by the passing LB load and SB store pass-through cases. No prior state or support transaction is needed.
New factor: Access-size decode onto data_width
Stimulus: A MEM-side store of a non-byte size (halfword or word class), with all other inputs defined. The EX-side funct3 is held at an access size different from the MEM-side one, so that taking the width from the wrong side would be visible.
Support/witness path: None. data_width is directly observable on a public port after combinational settling.
Public observations: data_width is fully binary and equals the size field of the applied mem_funct3.
Forbidden: Do not assert or claim coverage of ex_misaligned, load_result extension or lane selection, or store pass-through. Do not use reserved funct3 encodings. Do not sweep all sizes or offsets. Do not use a clock, reset or internal signals.

## Publica — incremento 3

Behavior: `ex_misaligned` is asserted for a halfword-size EX access whose address offset has bit 0 set.
Coverage gap: The EX-side misalignment flag has no witness. No current test observes `ex_misaligned`, including the basic edge case of a halfword access at an odd offset.
Prerequisites: None beyond the passing combinational witnesses: defined values on all inputs, followed by a settling delay. The output is directly observable and needs no prior state.
New factor: EX-side halfword misalignment detection
Stimulus: A halfword load or store class on the EX side at an odd address offset. The MEM side is held at defined values with a non-halfword size and an aligned offset, so that the flag can only come from the EX inputs.
Support/witness path: None required. `ex_misaligned` is a public output that depends directly on the EX inputs.
Public observations: `ex_misaligned` is a resolvable binary value and is asserted.
Forbidden: No internal signals, clock or reset. No reserved funct3 sizes. No exhaustive sweep of EX encodings or offsets. No new assertions on load extension, load lane selection, store data or width decode.

## Publica — incremento 4

Behavior: A byte-size EX access at an odd address offset leaves ex_misaligned deasserted.
Coverage gap: ex_misaligned has no witness for its deasserted value. In particular, the contract clause that a byte-size access is never misaligned, even at an odd address offset, is untested. The only existing misalignment case expects assertion, so an output stuck asserted, or a decode that ignores access size, would pass the current suite.
Prerequisites: The passing halfword odd-offset case shows that ex_misaligned can be observed and asserts for an EX-side access at an odd offset.; The passing suite shows that all inputs can be driven and combinational outputs sampled after a settling delay, with no clock or reset.
New factor: Byte access size on the EX side
Stimulus: An EX-side byte-size load or store class at an odd address offset. The MEM side is held at defined values that stay unrelated to the EX-side decision.
Support/witness path: No support sequence is needed. ex_misaligned is a public combinational output that is directly observable once all inputs are defined and have settled.
Public observations: ex_misaligned resolves to a binary value.; ex_misaligned is deasserted for the byte-size access at an odd offset.
Forbidden: Accessing internal signals or hierarchy; Using a clock or reset; Sweeping all funct3 values or address offsets; Using reserved funct3 encodings; Adding assertions about load_result, data_width or data_write_data as newly covered behavior


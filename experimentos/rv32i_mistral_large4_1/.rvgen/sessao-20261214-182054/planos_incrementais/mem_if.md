## Publica — incremento 1

Behavior: data_write follows mem_write as a store-enable pass-through
Coverage gap: T1 one-factor routing for mem_write to data_write has no public-port assertion; only data_addr passthrough is currently witnessed
Prerequisites: Existing test_mem_if_data_addr_passthrough already witnesses data_addr equals alu_result on the baseline input vector; no other prerequisite is needed because mem_if is combinational and has no state
New factor: mem_write to data_write routing
Stimulus: Scenario class: use the same baseline input vector as the existing data_addr witness, hold every other input unchanged, and drive only mem_write first to '0' and then to '1'; allow combinational settling and sample the public outputs
Support/witness path: The existing data_addr witness is reused as support: keep alu_result at the same baseline value and assert only that data_addr still equals alu_result, confirming the new factor did not disturb the already-witnessed path; the focal assertion is data_write equals mem_write
Public observations: data_write is '0' when mem_write is '0' and '1' when mem_write is '1'; data_addr remains equal to alu_result as a support observation only
Forbidden: Do not assert load_data, data_write_data, or data_width as the focal behavior in this case; do not use mem_width '11'; do not use unaligned halfword or word addresses; do not require internal signals or state; do not treat this as covering the store data path, load path, or load/store independence

## Publica — incremento 2

Behavior: load_en='0' gates load_data to the constant zero output
Coverage gap: Load-disable edge from normative T6: no public-port witness that load_en='0' forces load_data to zero while data_read_data and the selected byte are nonzero.
Prerequisites: Combinational settling only; already-passing public witnesses are data_addr=alu_result and data_write=mem_write pass-throughs, usable only as support; no internal state and no prior load/store behavior is required.
New factor: load_en='0' forces load_data to zero despite a nonzero would-be byte load result
Stimulus: A valid byte-access input scenario with mem_write='0', load_en='0', sign extension selected, an address whose low two bits select a nonzero byte, and a nonzero data_read_data word.
Support/witness path: No additional support sequence is needed because the disabled-load result is directly observable at load_data; the already-passing data_addr and data_write pass-through checks may be repeated only as support and are not counted as new coverage.
Public observations: Focal: load_data is zero. Support only: data_addr still equals alu_result and data_write is '0'; these are already witnessed and are not new evidence.
Forbidden: Do not use mem_width='11', unaligned halfword or word addresses, internal signals, clock-edge sampling, reserved or malformed encodings, or a load_en='1' selection/extension case as the focal behavior; do not count pass-through support as new coverage; do not enumerate all offsets or widths.

## Publica — incremento 3

Behavior: Store write-data remains the complete unshifted rs2_data even when the byte offset selected by the address is nonzero.
Coverage gap: T2 store-path edge: with a store asserted at an effective address whose low two bits are nonzero, data_write_data must still carry the full rs2_data with no byte-lane shifting or masking; the current suite never asserts data_write_data.
Prerequisites: mem_write to data_write pass-through already has a passing public assertion; data_addr to alu_result unmasked pass-through already has a passing public assertion; load_en deasserted gating load_data to zero already has a passing public assertion and may be held to isolate the store.
New factor: unshifted full-width store write-data at a nonzero byte offset
Stimulus: A single combinational input vector for a valid byte store: store enable asserted, load disabled, byte width selected, effective address with nonzero low two bits, and a distinguishable store source value.
Support/witness path: Use the already-witnessed data_write asserted and data_addr equal to the driven address only as support to establish the store context and unmasked address; these support facts are not newly covered.
Public observations: data_write_data equals the driven rs2_data in full while data_write is asserted and data_addr equals the driven address as support; no assertion on data_width or load_data is required for this focal behavior.
Forbidden: Do not use the reserved width encoding, unaligned halfword or word addresses, an asserted load enable, or claim load-data selection or extension coverage; do not assert data_width as new evidence; do not count the support pass-throughs as newly covered; keep the stimulus free of encodings, hex literals, Python, clock edges, and step-by-step test code.

## Publica — incremento 4

Behavior: word load returns the full 32-bit read word when load is enabled; the sign selector is ignored for word width
Coverage gap: enabled word-load result path: with load_en='1' and word width at an aligned address, load_data must be the whole data_read_data and must not depend on load_signed
Prerequisites: data_addr pass-through is already witnessed publicly; data_write follows mem_write in both states publicly; load_en='0' forcing load_data to zero is publicly witnessed; data_write_data full rs2 pass-through is publicly witnessed
New factor: enabled word-load result (load_en='1' with word width)
Stimulus: A valid aligned word-load scenario class with store disabled, load enabled, word width, a distinguishable 32-bit read word, an aligned effective address, and both sign-selector settings; plus a second scenario differing only in the read word.
Support/witness path: Use the already-witnessed pass-through outputs only as support (address and write-enable state); the focal public witness is the load_data port under load_en='1'. No internal state, clock edge, reset, or reserved width is used.
Public observations: data_addr equals the driven effective address (support only); data_write is '0' because the store is disabled (support only); load_data equals the full driven read word for both sign-selector settings (focal); load_data changes to the new full read word when only the read word changes (focal)
Forbidden: Do not count pass-through support assertions as new coverage; Do not use reserved width, unaligned word, or unaligned halfword vectors; Do not access internals or sample on a clock edge; Do not enumerate many addresses or read words; one distinguishable word plus the sign-selector variation is enough; Do not skip to byte or halfword selection/extension before this word-load witness


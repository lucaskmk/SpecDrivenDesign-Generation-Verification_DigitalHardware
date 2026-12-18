## Publica — incremento 1

Behavior: data_addr reproduces the 32-bit addr input exactly. The low two bits are not masked, and an address with bit 31 set is passed through unchanged.
Coverage gap: Pass-through routing of data_addr (data_addr = addr bit for bit, low two bits unmasked, bit 31 set). The only current witness checks load_data for LB lane 2 and never samples data_addr or any other pass-through output.
Prerequisites: None beyond the existing smoke test, which shows the unit simulates and that all inputs can be driven to known values. This is the simplest unwitnessed class: pure wiring with no selection, extension or dependence on other inputs.
New factor: Unmasked pass-through of the effective byte address to data_addr
Stimulus: Combinational scenario with a non-trivial address whose low two bits are non-zero and whose bit 31 is set. Hold store_data, data_read_data, funct3, mem_write and width_in at distinct non-trivial values that do not resemble the address, so crossed wiring would be detected. After the inputs settle, compare data_addr with addr over all 32 bits.
Support/witness path: None needed. data_addr is directly observable on a public output port.
Public observations: data_addr equals the driven addr exactly over all 32 bits, with the low two bits intact and bit 31 preserved. Only this one output is asserted as the focal fact.
Forbidden: Do not assert load_data, data_write, data_width or data_write_data as new coverage. Do not repeat the LB lane-select relation. Do not use clock, reset or internal signals. Do not enumerate multiple addresses or walking patterns. Do not rely on 'U' or 'X' values. Do not use reserved funct3 codes. Do not treat this as validating misaligned halfword or word loads.

## Publica — incremento 2

Behavior: data_write_data equals store_data bit for bit. It is not masked or narrowed to the access width, and it is not crossed with addr, data_read_data or any other input.
Coverage gap: Pass-through routing of data_write_data (strategy item 6). Only data_addr and one LB lane-2 positive load have public-port witnesses. Nothing shows that store_data reaches data_write_data unmodified across all 32 bits.
Prerequisites: The unit is combinational and settles after an input change. This is witnessed by the passing smoke test (load_data) and by the data_addr pass-through case. No other prerequisite is needed.
New factor: Full 32-bit routing of store_data to data_write_data
Stimulus: Scenario class: a store cycle with mem_write at 1 and width_in selecting byte. This is the narrowest width, so any width-based masking would show. store_data is a distinctive non-trivial 32-bit pattern whose upper 24 bits are non-zero. addr, data_read_data and funct3 hold different non-trivial values that do not resemble store_data, so crossed wiring would be detected. The inputs are driven, the unit settles, and data_write_data is sampled.
Support/witness path: None needed. data_write_data is directly observable through a public output port, so there is no support sequence.
Public observations: data_write_data equals the full 32-bit store_data. The upper 24 bits are specifically preserved even though width_in is byte.
Forbidden: Do not re-test data_addr routing. Do not assert load_data, data_write or data_width. Do not use misaligned accesses, reserved funct3 codes, or 'U'/'X' values. Do not use a clock or reset. Do not use internal signals. Do not combine this with a second varied factor, and do not enumerate widths or patterns as a sweep.

## Publica — incremento 3

Behavior: data_write equals mem_write exactly, with no gating or inversion by any other input. data_write is '1' when mem_write is '1' and '0' when mem_write is '0'.
Coverage gap: Pass-through of the single-bit mem_write to data_write (strategy item 6, data_write). The suite has no witness for data_write at either value. The existing witnesses cover only data_addr, data_write_data, and one LB lane-select load.
Prerequisites: None beyond the passing combinational pass-through witnesses for data_addr and data_write_data, which show the unit forwards inputs to outputs and settles after a short wait.
New factor: mem_write forwarded unchanged to data_write
Stimulus: A combinational scenario class. Drive every input to non-trivial values with a canonical load funct3, an aligned addr, distinct non-zero store_data and data_read_data, and a legal width_in. Apply a store cycle with mem_write at '1', settle, and sample. Then change only mem_write to '0' with every other input held, settle, and sample again.
Support/witness path: None needed. data_write is directly observable on a public output port, so no support sequence is required.
Public observations: After settling, data_write is '1' while mem_write is '1'. After only mem_write is toggled to '0', data_write is '0'. The held inputs (addr, store_data, funct3, width_in, data_read_data) have the same values in both samples. Assert only data_write. Do not assert other outputs.
Forbidden: Do not assert load_data, data_width, data_addr or data_write_data. Do not use a clock, rst or any reset gating. Do not drive reserved funct3 codes or unknown ('U'/'X') values. Do not enumerate funct3 or width_in. Do not use internal signals. Do not repeat the pass-through relations of data_addr or data_write_data.

## Publica — incremento 4

Behavior: data_width reproduces width_in exactly, with no gating by, or dependence on, any other input.
Coverage gap: data_width pass-through: no current test observes the data_width port. The suite already witnesses data_addr, data_write_data, data_write and one LB lane-select smoke check. Every other strategy claim, including the load-formatting classes, is still unwitnessed. Of those, data_width forwarding is the least complex missing behavior, because it needs no prior state and no transformation.
Prerequisites: The passing pass-through witnesses for data_addr, data_write_data and data_write give the baseline for holding the other inputs at distinct values. No load-formatting evidence is needed.
New factor: width_in forwarded to data_width
Stimulus: Combinational store-cycle scenario with mem_write asserted. Hold addr, store_data, funct3 and data_read_data at distinct non-trivial values that do not resemble a width code, so crossed wiring would show. Drive width_in to the halfword code and observe data_width. Then change only width_in to the word code and observe data_width again. Two different codes show that data_width follows width_in rather than being constant or derived from funct3 or the low address bits.
Support/witness path: None needed. data_width is directly observable on a public output port, so no support sequence is used.
Public observations: After settling, data_width equals the halfword code for the first drive and the word code for the second drive, as exact 2-bit equality. All held inputs are unchanged between the two observations.
Forbidden: Do not add load_data checks, byte or halfword lane selection, sign or zero extension, reserved funct3 sweeps, or a repeat of the data_addr, data_write_data or data_write relations. Do not enumerate every width or mem_write combination. Do not use the unused width code or any unknown or non-0/1 values. Do not use clocks, reset or internal signals.


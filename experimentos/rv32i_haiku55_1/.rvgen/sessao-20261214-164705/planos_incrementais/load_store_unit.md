## Publica — incremento 1

Behavior: On a byte store selector, store_data_out carries only the low byte of store_data_in, zero-extended, so no bit above bit 7 of store_data_in reaches the output.
Coverage gap: Store byte zero-fill: for SB (funct3 = 000), store_data_out must be store_data_in(7:0) zero-extended to 32 bits, with bits 31:8 forced to zero even when store_data_in has nonzero upper bits.
Prerequisites: Harness witness already passing: the existing LBU test shows that all inputs can be driven to known values and that outputs are sampled after combinational propagation with no clock.; No store-path witness is required beforehand. The store path is independent of the load-path selection witnessed by the current suite.
New factor: Nonzero upper bits of store_data_in on a byte store (SB).
Stimulus: Scenario class: a byte-store selector is applied with store_data_in whose low byte is distinct from zero and whose upper 24 bits are populated with nonzero, non-sign-pattern values, and mem_read_word held at a fixed control value. addr is held at a single fixed value; no other input is varied in this case.
Support/witness path: none required: the case observes the store output directly through its public port and needs no support sequence.
Public observations: store_data_out must equal the zero-extended low byte of store_data_in, with bits 31:8 equal to zero.; The asserted expected value must state the low byte and the zero upper bits explicitly.
Forbidden: Do not state binary encodings, instruction words, or hexadecimal literals in the stimulus description.; Do not vary addr in this case; address independence is a separate behavior and must not be combined here.; Do not vary funct3 away from the byte-store selector.; Do not assert load_data, data_width, or any output that is not needed to witness the store zero-fill.; Do not use internal signals or hierarchy, and do not add clock or reset handling.; Do not select reserved or misaligned encodings as evidence.; Do not repeat the LBU causal relation with different literals; this case is a new store-side transformation.

## Publica — incremento 2

Behavior: LB sign-extends the selected byte from bit 7 to bit 31 on load_data. The same selected byte under LBU is zero-extended, so the sign-extension rule is the only change.
Coverage gap: Load byte sign extension (LB) when the selected byte has its most significant bit set. Byte-lane selection and zero extension are witnessed only by LBU at addr=01. No passing test shows that LB sign-extends the selected byte.
Prerequisites: Byte-lane selection is witnessed: the passing LBU test selects byte offset 01 of the supplied word and returns it.; Zero extension of the selected byte is witnessed by the same LBU test, whose selected byte has its MSB clear.; Control inputs are driven to known values before the first sample, and the outputs are read after combinational propagation with no clock.
New factor: Signedness of the byte load: LB sign extension of a selected byte whose MSB is set.
Stimulus: Scenario class: a byte load of the signed (sign-extending) kind, applied to a byte-offset lane whose selected byte has its most significant bit set. The memory word is one that also contains bytes with the MSB clear, so lane distinctness is preserved. Use the lowest byte offset for this case, since byte selection is already witnessed. Only the signedness selector changes relative to the passing LBU case.
Support/witness path: Support sequence: the passing smoke test test_load_store_unit_lbu_selects_zero_extended_byte, which establishes that the byte at the addressed offset is the value returned by the unit. Support behaviour is not counted as newly covered. Only load_data is asserted in the new case.
Public observations: load_data is sampled after combinational propagation of the new inputs.; load_data upper 24 bits must equal the sign-extension pattern of the selected byte, and bits 7:0 must equal the selected byte.
Forbidden: Do not assert data_width, store_data_out, or any internal signal in this case.; Do not repeat the LBU zero-extension relation with different literals; the case must differ by signedness.; Do not use halfword selectors (LH, LHU) or store selectors.; Do not use misaligned or out-of-contract addr values.; Do not write binary literals or long repeated bit strings in comments or messages; use hexadecimal integers.; Do not create a second clock or reset; the unit is purely combinational.

## Publica — incremento 3

Behavior: data_width equals funct3(1 downto 0) when funct3 selects a word-width access.
Coverage gap: data_width output for the word-width funct3 selector (funct3 = 010): no public-port witness exists for the width output, and the store/load witnesses assert only data_load/store values.
Prerequisites: Existing LBU smoke test: establishes that the unit is driven combinationally and sampled after a Timer with no clock.; Existing SB witness (lote-001-caso-01): establishes that store-path outputs are observable on the public ports without a clock.
New factor: width output for the word selector
Stimulus: Drive funct3 to the word-width selector class (the one whose width field is the word encoding), with addr at the lowest offset and a fixed mem_read_word and store_data_in. No other selector class is exercised in this case.
Support/witness path: none required; the focal output is directly observable on data_width with no support sequence
Public observations: data_width is asserted equal to the word-width encoding derived from funct3(1 downto 0).
Forbidden: Do not assert load_data or store_data_out in this case; they belong to separate behaviors.; Do not vary funct3 across multiple values; this case covers only the word-width selector.; Do not write binary literals, instruction words, Python code, or clock/test steps in the case description.; Do not select reserved or unallocated encodings (for example funct3 = 011 or 111) as the witness for this behavior.

## Publica — incremento 4

Behavior: For the word-store selector, store_data_out carries all 32 bits of store_data_in unchanged.
Coverage gap: Store word (SW, funct3 = 010) pass-through: store_data_out must equal the full 32-bit store_data_in with no zero-fill and no lane change, for an in-contract address.
Prerequisites: lote-001-caso-01.py: store_data_out is observable on the public port and the store-value route has a passing witness.; lote-003-caso-01.py: the word selector encoding is already witnessed for data_width.
New factor: Word store pass-through of the full 32-bit store value.
Stimulus: Select the word-store encoding with the address at its lowest in-contract offset. Drive store_data_in with a word whose four bytes are all distinct and whose upper half is nonzero. mem_read_word is held at a fixed control value. Allow combinational propagation with no clock.
Support/witness path: None required beyond the existing public store_data_out observation path, witnessed by lote-001-caso-01.py. The support behaviour is not counted as newly covered.
Public observations: store_data_out equals store_data_in in all 32 bits.
Forbidden: Do not assert load_data, data_width, or any other output in this case.; Do not use addr values outside the CPU contract for SW, such as the offset 11 case, as evidence of the claim.; Do not vary addr, and do not add a second value or a second funct3 to this case.; Do not reference internal signals, hierarchy, clock, or reset.; Do not write binary strings or long bit literals in stimulus, comments, or messages.


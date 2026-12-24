## Publica — incremento 1

Behavior: store_data_out reproduces store_data_in unchanged for a byte-class store whose address has both low offset bits set. The value is not moved to the addressed byte lane and its upper bits are not masked to the access size.
Coverage gap: Store path pass-through: no public witness yet that store_data_out equals store_data_in bit for bit, with no shift to a byte lane and no masking of upper bits, for a narrow-size store at a non-zero byte offset.
Prerequisites: None beyond the combinational drive-wait-sample pattern already witnessed by the passing LB smoke test. The store path depends only on store_data_in and needs no prior state or other untested behavior.
New factor: Identity pass-through of the store value on store_data_out.
Stimulus: One combinational scenario: a byte-size store (SB class, write qualifier asserted, read qualifier deasserted) at an effective address whose two low bits are both set. The store value is a wide word with four pairwise distinct non-zero bytes and non-zero upper bits, so lane shifting or masking to the low byte would be visible. read_data is held at a different, unrelated fixed word so it cannot be mistaken for the store value.
Support/witness path: None required. The focal behavior is directly observable on the store_data_out port after the inputs settle.
Public observations: After a non-zero settle time, store_data_out equals the full 32-bit store_data_in value exactly: every byte is in its original position and the upper bits are intact. The assertion message reports the expected and observed values in hexadecimal.
Forbidden: Do not access internal signals or hierarchy. Do not use a clock or reset, since the entity has neither. Do not assert data_width, load_data or the misalignment flags in this case, because those are separate behaviors not yet covered. Do not sweep all funct3 values, all offsets or many data patterns. Do not use undefined input values. Do not remove or weaken the existing LB test.

## Publica — incremento 2

Behavior: For an unsigned byte load, load_data equals the byte selected by addr(1 downto 0), zero-extended to 32 bits. The upper 24 bits are all zeros even though the selected byte's most significant bit is one, and the low 8 bits are the same as in the signed case.
Coverage gap: Extension control by funct3(2): zero-extension of the selected byte for an unsigned byte load (LBU class). The suite only witnesses sign-extension (LB); no check shows that the upper bits of load_data are cleared when the selected byte has its most significant bit set.
Prerequisites: Byte lane selection with sign-extension at a non-zero byte offset already has a passing witness (smoke test: LB at byte offset one with only the selected byte having its MSB set). Store pass-through is witnessed but is not needed here.
New factor: funct3(2) set to one (unsigned byte load) so the selected byte is zero-extended instead of sign-extended
Stimulus: Purely combinational scenario that mirrors the existing signed byte-load witness and changes only the signedness selector. Drive an unsigned byte-load size/extension selector (LBU class), an address whose two low bits select byte lane one, the load qualifier active, and the store qualifier inactive. Drive a read word with four pairwise distinct bytes in which only the selected byte has its most significant bit set, and in which bit 31 of the word is clear. Hold the store value at a fixed baseline. Wait a non-zero simulation time, then sample.
Support/witness path: None required: the focal behavior is directly observable on load_data through the public ports, with no prior state or support transaction.
Public observations: Assert the full 32-bit load_data: the low 8 bits equal the selected byte of read_data (lane one) and the upper 24 bits are all zeros. The assertion message must report the expected and observed values in hexadecimal.
Forbidden: Do not access internal signals or hierarchy. Do not use a clock or reset (the entity has none). Do not drive undefined input bits. Do not re-assert the sign-extended LB result as new evidence. Do not also vary the byte lane, the size class, the qualifiers or the upper address bits in this case. Do not assert the misalignment flags, data_width or store_data_out here. Do not enumerate multiple lanes or data patterns.

## Publica — incremento 3

Behavior: For an aligned word load (LW size class), load_data equals read_data exactly, with no byte selection and no extension applied.
Coverage gap: Word-class load path (Test strategy item 5): no test yet shows that a word access passes read_data to load_data bit for bit. The suite only witnesses byte-class loads (LB sign-extension, LBU zero-extension) and the store pass-through.
Prerequisites: Already witnessed by passing tests: load_data is observable and driven combinationally for a load with mem_read asserted (LB and LBU cases). No prior state is needed because the unit is purely combinational.
New factor: Word size class on the load path (full-word pass-through instead of byte selection with extension).
Stimulus: One combinational scenario: an LW-class access (word size, mem_read asserted, mem_write deasserted) at a word-aligned address. The read_data word has four pairwise distinct bytes, with mixed most-significant bits across bytes and across the two halves, so that any byte selection, halfword selection, sign-extension or zero-extension would give a different result from the full word. store_data_in is held at a value sharing no byte with the read word.
Support/witness path: None needed. The focal behavior is directly observable on the load_data output port in the same combinational evaluation.
Public observations: After a non-zero settle time, load_data is fully resolved and equals the driven read_data word across all 32 bits.
Forbidden: Do not access internal signals or hierarchy. Do not use a clock or reset (the entity has neither). Do not assert misalignment flags, data_width or store_data_out in this case. Do not use a misaligned address or sweep address offsets. Do not enumerate multiple read words or funct3 values. Do not use a read word whose bytes or halves are equal, or whose value would coincide with a byte or halfword extension result. Do not drive undefined input bits.

## Publica — incremento 4

Behavior: For a halfword-class access, data_width reports the halfword encoding (the middle value: neither the byte encoding nor the word encoding), derived purely from the low two bits of funct3.
Coverage gap: Test strategy item 1 (data_width decode): no existing case observes the data_width output at all. All four passing cases assert only load_data or store_data_out, so the size-class decode from funct3(1 downto 0) has no public-port witness.
Prerequisites: None beyond the purely combinational drive-wait-sample pattern already witnessed by the four passing cases. data_width depends only on funct3(1 downto 0) and needs no prior state, no data routing and no qualifier.
New factor: Observation of data_width for the halfword size class.
Stimulus: A single combinational scenario representing an aligned halfword store (SH class): funct3 selects the signed halfword class, the address is halfword-aligned, the store qualifier is active and the load qualifier is inactive, and the store data and read data are held at fixed, non-trivial, mutually distinct baseline values. All inputs are driven to fully defined values, the outputs are allowed to settle, and then they are sampled.
Support/witness path: None required. data_width is directly observable on a public output port in the same combinational evaluation; no support sequence or auxiliary transaction is needed.
Public observations: data_width is fully resolved and equals the halfword encoding. It is not the byte encoding, not the word encoding and not the never-produced all-ones encoding. The assertion message reports expected and observed values.
Forbidden: Do not access internal signals or hierarchy. Do not use a clock or reset (the entity has neither). Do not assert load_data, store_data_out or the misalignment flags as focal facts in this case. Do not sweep all funct3 values or enumerate addresses or data. Do not use undefined input bits. Do not combine with a misaligned address or with both qualifiers active. Do not remove or weaken existing assertions.


## Publica — incremento 1

Behavior: Selecting each of the four little-endian byte lanes from the 32-bit memory word via addr_low during a signed byte load and sign-extending from the selected byte's most significant bit independently of unselected lanes.
Coverage gap: Byte lane selection across all four little-endian byte offsets for signed byte loads (LB)
Prerequisites: Signed byte load at byte offset one with a negative selected byte (witnessed by test_lsu_smoke).
New factor: Byte lane selection across all four little-endian offsets
Stimulus: Hold data_width at byte width and load_unsigned negated for signed extension, drive mem_read_data with a word containing four distinct byte values with alternating most significant bits across the four lanes, and sweep addr_low across all four byte offsets.
Support/witness path: Direct combinational observation on output port load_data for each driven input combination on addr_low, data_width, load_unsigned, and mem_read_data.
Public observations: For every byte offset, load_data matches the corresponding little-endian byte slice of mem_read_data sign-extended from its own most significant bit to the upper 24 bits, unaffected by the values or sign bits of the three unselected byte lanes.
Forbidden: Do not vary data_width away from byte width, do not assert load_unsigned, do not access internal signals, and do not introduce clock or reset assumptions.

## Publica — incremento 2

Behavior: When byte width and unsigned extension mode are selected, each addressed byte lane is routed to the lowest byte of load_data with all upper bits cleared to zero, even when the selected byte or unaddressed bytes have their most significant bit set.
Coverage gap: Unsigned byte load zero-extension across all four byte lanes (LBU)
Prerequisites: Byte lane addressing across all four byte offsets (witnessed by test_lsu_signed_byte_lane_selection); Single-lane signed byte extraction (witnessed by test_lsu_smoke)
New factor: unsigned zero-extension mode for byte loads
Stimulus: Drive byte width and unsigned extension mode across all four byte lane offsets using input data words containing distinct byte values where both sign-bit-set and sign-bit-clear bytes appear in the addressed lane while unaddressed lanes carry opposite sign bits.
Support/witness path: Direct combinational observation on the load_data output port; no support sequence required.
Public observations: load_data lower eight bits match the addressed little-endian byte lane for every byte offset; load_data upper twenty-four bits are zero regardless of whether the selected byte or unaddressed lanes have their most significant bit set
Forbidden: Do not test halfword or word widths in this case; Do not inspect internal signals or use clock/reset stimuli; Do not test out-of-contract width or misaligned encodings

## Publica — incremento 3

Behavior: When word access width is selected at the aligned base offset, all four bytes of the incoming memory word pass directly to the load output without truncation or extension, unaffected by the unsigned load control.
Coverage gap: Word load pass-through (LW) across signed and unsigned extension control modes
Prerequisites: Passing witnesses for combinational load output propagation and unsigned extension control handling on byte accesses in the existing smoke, signed byte, and unsigned byte tests.
New factor: word width pass-through routing
Stimulus: Select the word access width at the aligned base offset with a memory read word containing four distinct byte values and an asserted most significant bit, evaluating both extension mode settings.
Support/witness path: Direct combinational drive of data_width, addr_low, load_unsigned, and mem_read_data with direct observation of load_data.
Public observations: The observed load_data equals the full input memory read word identically under both signed and unsigned extension control settings.
Forbidden: Do not access internal signals, do not include clock edges or test steps, and do not mix halfword or misaligned width classes into this case.

## Publica — incremento 4

Behavior: With halfword width and signed extension selected, lsu extracts either the lower or upper 16-bit aligned halfword from mem_read_data based on addr_low and sign-extends from bit 15 of the selected halfword to 32 bits, unaffected by the unselected halfword or the lower byte sign bit.
Coverage gap: Signed halfword load lane selection and sign extension across aligned halfword offsets
Prerequisites: Signed byte lane selection and sign extension (LB); Unsigned byte lane selection and zero extension (LBU); Word load pass-through (LW)
New factor: Halfword access width selection for signed halfword loads
Stimulus: Purely combinational scenario class driving halfword access width and signed extension mode on a 32-bit memory word whose lower halfword has a clear halfword sign bit with a set low-byte sign bit and whose upper halfword has a set halfword sign bit with a clear low-byte sign bit, evaluated at both aligned halfword offsets.
Support/witness path: Direct combinational observation of load_data resulting from driving addr_low, data_width, load_unsigned, and mem_read_data.
Public observations: At the lower aligned halfword offset, load_data carries the lower halfword in bits 15 downto 0 with zeros in bits 31 downto 16; at the upper aligned halfword offset, load_data carries the upper halfword in bits 15 downto 0 with ones in bits 31 downto 16.
Forbidden: Do not combine unsigned halfword mode in the same case; Do not test misaligned halfword offsets or reserved data_width encodings; Do not reference internal DUT signals or hierarchy; Do not include clock edges or reset sequences


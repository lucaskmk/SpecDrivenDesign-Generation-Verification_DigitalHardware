## Publica — incremento 1

Behavior: For signed byte loads, load_unit extracts the little-endian byte selected by addr_offset into the lowest eight bits of load_data and fills the upper twenty-four bits with copies of that selected byte's sign bit across all four byte lanes and both sign polarities.
Coverage gap: Signed byte lane selection across all four byte offsets, covering both non-negative and negative byte sign bits
Prerequisites: Single signed byte extraction at byte offset one with a negative byte value
New factor: Signed byte lane selection across all four byte offsets
Stimulus: Combinational byte-load scenario holding unsigned extension disabled while sweeping all four byte-offset positions across a multi-byte word containing four distinct bytes with mixed sign bits, an inverted-sign-bit twin word, and byte sign-bit threshold values at the lowest byte offset.
Support/witness path: Drive raw_data, addr_offset, width, and is_unsigned directly on the public input ports, allow combinational propagation, and observe load_data.
Public observations: load_data matches the little-endian byte selected by addr_offset sign-extended to thirty-two bits for all four byte offsets, both sign-bit polarities, and byte sign-bit boundaries
Forbidden: Do not test unsigned extension mode, halfword width, word width, or reserved width in this case; Do not inspect internal signals or assume undeclared ports such as clock or reset

## Publica — incremento 2

Behavior: When byte transfer width is selected with unsigned extension asserted, load_unit places the little-endian byte selected by addr_offset in the lowest eight bits of load_data and fills the upper twenty-four bits with zeros even when the selected byte's most-significant bit is one.
Coverage gap: Unsigned byte zero-extension mode (LBU) across all four byte offsets and both sign-bit polarities.
Prerequisites: Byte lane selection and signed byte extension across all four byte offsets and both sign-bit polarities (passing in test_load_unit_smoke and test_load_unit_signed_byte_lane_selection).
New factor: Unsigned zero-extension mode for byte loads
Stimulus: Hold the transfer width at byte size while asserting the unsigned extension control across all four byte lane offsets using multi-byte source words whose lanes contain distinct bytes with alternating clear and set most-significant bits, plus byte boundary values whose most-significant bit is set.
Support/witness path: Direct combinational observation on public output port load_data after driving public input ports raw_data, addr_offset, width, and is_unsigned; no sequential support sequence is required.
Public observations: The lowest eight bits of load_data match the little-endian byte slice of raw_data selected by addr_offset.; The upper twenty-four bits of load_data are all zero when unsigned extension is active, including when the selected byte has its most-significant bit set.
Forbidden: Do not introduce halfword, full-word, or reserved transfer widths in this case.; Do not reference internal signals or non-public hierarchy.; Do not repeat signed-only byte tests without toggling or exercising unsigned extension.

## Publica — incremento 3

Behavior: When halfword transfer width is selected, the combinational load unit extracts either the lower or upper sixteen-bit halfword from the aligned thirty-two-bit input word without byte swapping according to the upper bit of the byte offset, and fills the upper sixteen output bits with copies of the selected halfword sign bit in signed mode or zeros in unsigned mode.
Coverage gap: Halfword lane selection and sub-word extension control class for halfword load operations
Prerequisites: Byte lane selection across all byte offsets with sign extension (signed byte load witness); Byte sub-word zero extension across all byte offsets (unsigned byte load witness)
New factor: halfword transfer width lane selection
Stimulus: Combinational scenario class holding the width input at halfword transfer size while driving distinguishable source words whose lower and upper halfwords contain distinct internal bytes with opposite sign bits across both aligned and misaligned address offsets, toggling between signed and unsigned extension modes, along with halfword sign-bit boundary inputs.
Support/witness path: Direct combinational port driving on raw_data, addr_offset, width, and is_unsigned with direct observation of load_data through the declared public interface.
Public observations: Low-half address offsets place the lower sixteen-bit slice of raw_data into the low sixteen bits of load_data without byte swapping, and high-half offsets place the upper sixteen-bit slice there; Misaligned odd address offsets resolve deterministically to the same halfword slice as their corresponding even aligned offsets; Upper sixteen bits of load_data match the selected halfword sign bit in signed mode and evaluate to zero in unsigned mode; Halfword sign-bit boundary values transition accurately between zero-filled and sign-filled upper bits
Forbidden: Reserved transfer width encoding with no legal RV32I assembly witness; Full-word pass-through scenarios belonging to the separate word control class; Repeating byte-width lane selection already covered; Accessing internal hierarchy or non-declared signals; Assuming clock edges or sequential state

## Publica — incremento 4

Behavior: When configured for full-word transfer width, load_data outputs raw_data unchanged without truncation, byte reordering, or extension, regardless of addr_offset or is_unsigned.
Coverage gap: Full-word load pass-through (LW) invariance across byte offsets and extension modes
Prerequisites: Byte lane selection with signed extension; Byte lane selection with zero extension; Halfword lane selection with signed and unsigned extension
New factor: Word-width pass-through invariance across address offsets and extension mode
Stimulus: Combinational scenario class selecting full-word transfer width and driving distinct non-symmetric four-byte words of both negative and positive sign-bit polarities along with full-word boundary values across all four byte-offset selections and both signed and unsigned extension settings.
Support/witness path: Direct combinational driving of load_unit public input ports (raw_data, addr_offset, width, is_unsigned) and direct observation of load_data; no support sequence is needed.
Public observations: load_data matches raw_data bit-for-bit across every combination of addr_offset and is_unsigned in full-word width mode; Distinct byte ordering and sign-bit polarity are preserved without byte swapping, partial masking, or unintended extension
Forbidden: Accessing internal signals or hierarchy beyond the declared load_unit ports; Assuming clock edges or reset behavior on the purely combinational entity; Selecting reserved width encodings that have no legal RV32I assembly witness; Repeating byte or halfword load cases already covered


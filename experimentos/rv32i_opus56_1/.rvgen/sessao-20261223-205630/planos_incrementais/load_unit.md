## Publica — incremento 1

Behavior: For LBU, load_data carries the selected byte in its low eight bits and zeros in all higher bits, even when the selected byte has its sign bit set.
Coverage gap: T1 byte extension class: LBU zero extension of a selected byte whose most significant bit is set. The current suite only witnesses LB sign extension at byte offset one.
Prerequisites: Selection of the byte at offset one and its placement in the low eight output bits, already witnessed by test_load_unit_smoke; Sign extension of a negative byte by LB, already witnessed by test_load_unit_smoke
New factor: zero extension of the selected byte
Stimulus: Hold the same source word and byte offset as the existing LB smoke case, so that the selected byte has its sign bit set, and change only the load operation from LB to LBU.
Support/witness path: No support sequence is needed: the component is combinational, all three inputs are driven directly, and the result is directly observable on load_data.
Public observations: The low eight bits of load_data equal the selected byte; All higher bits of load_data are zero, with the full 32-bit output compared exactly
Forbidden: Accessing internal signals or hierarchy; Using undeclared ports such as a clock, reset or enable; Changing the source word or the byte offset relative to the existing smoke case; Adding halfword or word loads, or an offset sweep, to this case; Using reserved or invalid load selector encodings; Repeating the LB sign-extension check as new evidence

## Publica — incremento 2

Behavior: For a byte load, changing only addr_low selects a different little-endian byte lane of the same aligned word and places it in load_data(7 downto 0).
Coverage gap: T1 byte selection: no passing test shows that addr_low determines which byte of mem_data is selected. Both existing witnesses use byte offset 1, so an implementation that always returns byte 1 would pass the current suite.
Prerequisites: LB at byte offset 1 selects the byte and sign-extends it (passing: test_load_unit_smoke); LBU at byte offset 1 zero-extends a byte whose sign bit is set (passing: test_load_unit_lbu_zero_extends_negative_byte)
New factor: Dependence of the selected byte lane on addr_low
Stimulus: Unsigned byte load (LBU) from source word A at the highest byte offset (3). The source word and operation are the same as in the approved LBU case, and only the byte offset differs. All four bytes of the source word are distinct, so selecting any other lane gives a different result.
Support/witness path: None required: the unit is combinational, and the focal behavior is directly observable on load_data after settling. The already passing LBU case at offset 1 is the comparison point and is not counted as new coverage.
Public observations: load_data(7 downto 0) equals the most significant byte of mem_data, not the byte at offset 0, 1 or 2; load_data(31 downto 8) is all zeros, consistent with the already witnessed LBU extension; All 32 bits of load_data are defined and match the expected value exactly
Forbidden: Accessing internal signals or hierarchy, or requiring a particular implementation structure; Using undeclared ports such as a clock, reset or enable; Using invalid or reserved funct3 encodings; Repeating byte offset 1 with different literals as if it were new evidence; Sweeping all offsets, source words or operations exhaustively; Adding halfword, word or sign-boundary checks to this case

## Publica — incremento 3

Behavior: With the LW selector, load_data equals the whole aligned memory word bit for bit, with no byte extraction, shift, rotation or extension, even when the byte offset is nonzero.
Coverage gap: T3 word pass-through (LW): no passing test selects the word operation. The suite covers only LB sign extension at offset 1, LBU zero extension at offset 1, and LBU byte selection at offset 3. Halfword selection and extension (T2) is also uncovered, but it is more complex because it needs both item selection and extension, so it is left for the last case.
Prerequisites: The selector input changes the formatting result for fixed data and offset: witnessed by the passing LB and LBU tests at byte offset 1.; The highest byte offset is routed and has an observable effect in a byte load: witnessed by the passing LBU test at byte offset 3.
New factor: Full-word pass-through selected by the LW operation
Stimulus: Present an aligned memory word with four distinct bytes and select the LW operation, holding the same source word and highest byte offset used by the approved LBU highest-byte case, so that only the load operation differs from that case.
Support/witness path: No support sequence is needed: the component is purely combinational, and the focal behavior is directly observable on load_data after settling with all three inputs driven.
Public observations: load_data equals the driven mem_data across all 32 bits.; load_data is fully resolved, with no undefined bits.
Forbidden: Accessing internal signals or hierarchy; Assuming a clock, reset, enable or any other undeclared port; Using invalid or reserved funct3 encodings; Repeating the LB or LBU selection and extension checks as new evidence; Adding halfword behavior to this case; Sweeping all offsets or enumerating multiple data words; Checking only part of load_data instead of all 32 bits

## Publica — incremento 4

Behavior: For LHU, load_data carries the halfword of mem_data selected by the upper bit of addr_low, placed in the low 16 bits with bit order preserved and zeros above it.
Coverage gap: T2 halfword selection: no passing test exercises a halfword load. The suite has witnesses only for byte selection with sign extension (LB), byte selection with zero extension (LBU, at two offsets) and word pass-through (LW).
Prerequisites: Zero extension of a selected item whose sign bit is set: witnessed by test_load_unit_lbu_zero_extends_negative_byte; Offset-driven selection from the upper part of the word: witnessed by test_load_unit_lbu_addr_low_selects_highest_byte; Full-width routing of the source word at the same offset: witnessed by test_load_unit_lw_word_pass_through
New factor: halfword-sized item selection
Stimulus: Unsigned halfword load (LHU) from the same source word and the same highest byte offset already used by the passing LBU and LW cases, so that only the load operation changes. The source word has four distinct bytes and two distinct halfwords, and its upper halfword has its sign bit set.
Support/witness path: None needed: the behavior is directly observable on load_data after combinational settling, with mem_data, addr_low and funct3 all driven to defined values.
Public observations: The low 16 bits of load_data equal the upper halfword of mem_data, with bit order preserved; The high 16 bits of load_data are all zero; All 32 bits of load_data are defined and match the expected value exactly
Forbidden: Access to internal signals or hierarchy; Use of clk, rst or any other undeclared port; Reserved, illegal or unallocated funct3 encodings; Additional focal behaviors, such as LH sign extension or a comparison across several offsets; Exhaustive or randomized sweeps of words, offsets or operations; Repeating the existing LB, LBU or LW relations with different literals


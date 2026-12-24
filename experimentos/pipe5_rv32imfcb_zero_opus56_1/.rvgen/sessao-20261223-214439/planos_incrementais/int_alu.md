## Publica — incremento 1

Behavior: With both operands held constant, alu_op alone determines which defined operation's function appears on result.
Coverage gap: Test strategy item 1 (Selector decoding), defined codes only: the suite witnesses only ADD with one operand pair, so nothing shows that alu_op selects any other function. An implementation that always adds would pass.
Prerequisites: Passing witness test_int_alu_add_smoke: operands reach result combinationally, and the ADD selector yields the modular sum.
New factor: Selection of the result function by alu_op
Stimulus: Hold one asymmetric operand pair constant, with a non-zero second operand and a non-zero shift amount in its low bits. Step alu_op through every defined operation of the normative Operations table, letting the outputs settle after each change. Choose the pair so that easily confused operations give different results where the semantics allow, such as ADD versus SUB, logical versus arithmetic right shift, left versus right rotate, signed versus unsigned comparison, and plain versus inverted-operand logic.
Support/witness path: None required: alu_op, op_a and op_b are driven directly, and result is observed directly after combinational settling.
Public observations: For each defined selector, all 32 bits of result equal the value given by an independent model of the normative Operations table for the same fixed operands.; result changes according to the selected operation while op_a and op_b stay constant.; A mismatch report identifies the operation, both operands, and the expected and observed results.
Forbidden: Driving reserved or unallocated alu_op codes; Accessing internal signals or hierarchy; Assuming a clock, reset, handshake or any undeclared port; Varying the operands during the selector sweep; Adding operand-dependent edge cases such as shift amount limits, zero-input counts, signed extremes or a zero Zicond condition; Repeating only the existing ADD relation with different literals; Removing or weakening the existing ADD smoke test

## Publica — incremento 2

Behavior: When op_a contains no set bit, the leading-zero and trailing-zero counts both return the full operand width, thirty-two.
Coverage gap: Zero-source count edge case: CLZ and CTZ of an all-zero op_a must return 32. The current suite only applies a non-zero op_a, so both counts are witnessed only when a set bit terminates the scan.
Prerequisites: Selector decoding of CLZ and CTZ is witnessed by test_int_alu_selector_decoding_defined_ops.; CLZ and CTZ results for a non-zero source are witnessed by the same test.; Combinational drive, settle and sample of result is witnessed by test_int_alu_add_smoke.
New factor: Absence of any set bit in the source operand of a zero-count operation
Stimulus: Hold op_a at all zeros and op_b at a constant non-zero value, select the leading-zero count and then the trailing-zero count, and sample result after combinational settling for each. Both selections exercise the same no-set-bit edge case from opposite scan directions.
Support/witness path: None required: the focal behavior is directly observable on result from alu_op, op_a and op_b.
Public observations: result equals thirty-two across all 32 bits when CLZ is selected with an all-zero op_a.; result equals thirty-two across all 32 bits when CTZ is selected with an all-zero op_a.; result contains only 0 and 1 values after settling.
Forbidden: Accessing internal signals, hierarchy or undeclared ports; Assuming a clock, reset, handshake or flag; Selecting reserved alu_op codes; Repeating the full selector sweep or counting non-zero sources as new evidence; Adding other operations, Zicond conditions or shift-amount edge cases to this case; Exhaustive or randomized operand enumeration

## Publica — incremento 3

Behavior: When all bits of op_b are zero, the Zicond selection is the opposite of the non-zero case: CZERO_EQZ returns zero and CZERO_NEZ returns op_a unchanged.
Coverage gap: Zicond condition with op_b equal to zero. The approved selector sweep exercises CZERO_EQZ and CZERO_NEZ only with a non-zero op_b, so the zero side of the condition has no public-port witness.
Prerequisites: The CZERO_EQZ and CZERO_NEZ selector codes are decoded correctly, as witnessed by test_int_alu_selector_decoding_defined_ops.; With a non-zero op_b, CZERO_EQZ returns op_a and CZERO_NEZ returns zero, as witnessed by test_int_alu_selector_decoding_defined_ops.
New factor: Zicond condition operand equal to zero
Stimulus: Hold op_a at one constant non-zero value with a mixed bit pattern and hold op_b at zero. Select CZERO_EQZ and then CZERO_NEZ, letting the combinational output settle after each selection.
Support/witness path: None required: the focal behavior is directly observable on result from the driven alu_op, op_a and op_b.
Public observations: With CZERO_EQZ selected and op_b zero, all 32 bits of result are zero.; With CZERO_NEZ selected and op_b zero, result equals op_a in all 32 bits.; result contains only 0 and 1 values after settling.
Forbidden: Accessing internal signals or any port not declared by int_alu.; Assuming a clock, reset, handshake or stored state.; Using reserved alu_op codes.; Using a zero op_a, which would make both Zicond results indistinguishable.; Repeating the non-zero op_b condition as new evidence.; Sweeping one-hot op_b values or adding unrelated operations to this case.

## Publica — incremento 4

Behavior: When the bit of op_a selected by op_b[4:0] is initially 0, BSET and BINV each return op_a with only that bit changed to 1, BCLR returns op_a unchanged, and BEXT returns zero.
Coverage gap: Bit-index operations (Test strategy item 7) with the addressed bit initially 0. In the selector-decoding test, the bit of op_a addressed by op_b[4:0] is already 1, so BSET is only seen returning op_a unchanged, BINV is only seen clearing a bit, BCLR is only seen clearing a set bit, and BEXT is only seen returning 1. A BSET that merely passes op_a through would pass the current suite.
Prerequisites: Selector decoding of BCLR, BEXT, BINV and BSET is witnessed by test_int_alu_selector_decoding_defined_ops.; Selection of the addressed bit through op_b[4:0], with non-zero upper bits of op_b ignored, is witnessed by the same test with the addressed bit initially 1.
New factor: The addressed bit of op_a is initially 0 instead of 1.
Stimulus: Hold constant one operand pair in which op_a is a mixed pattern of ones and zeros and op_b[4:0] selects an interior bit position where op_a holds 0, with the neighbouring bits of op_a holding 1. Apply the four single-bit operations BCLR, BEXT, BINV and BSET to this same pair, changing only the operation selector.
Support/witness path: None required. The focal behavior is directly observable on result after combinational settling, with alu_op, op_a and op_b driven directly.
Public observations: For BSET, result equals op_a with only the addressed bit changed to 1.; For BINV, result equals op_a with only the addressed bit changed to 1.; For BCLR, result equals op_a unchanged.; For BEXT, all 32 bits of result are zero.; For all four operations, result contains only 0 and 1 values.
Forbidden: Do not access internal signals or hierarchy; use only alu_op, op_a, op_b and result.; Do not assume a clock, reset or handshake.; Do not use reserved alu_op codes.; Do not choose an index whose addressed bit in op_a is already 1, since that repeats the existing witness.; Do not sweep all indices or enumerate operand patterns.; Do not add other operation classes or unrelated edge cases, such as shift amount zero, equal operands or positive sign extension.


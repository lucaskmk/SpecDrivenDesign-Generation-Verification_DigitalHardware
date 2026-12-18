## Publica — incremento 1

Behavior: With alu_op selecting XOR, result equals the bitwise exclusive-or of a and b, with each result bit depending on both operands at that bit position.
Coverage gap: Bitwise XOR of two non-zero operands with overlapping and non-overlapping bit patterns (control class: arithmetic/logic operation selection, behavior of XOR on both operands). No passing public-port witness exists for any operation other than ADD.
Prerequisites: Settle check point of 1 ns after the last input change is accepted (passing smoke test test_alu_add_smoke establishes the drive-wait-sample protocol).
New factor: XOR operation selection with both operands non-zero
Stimulus: Drive a and b to two non-zero operands whose set bits partly coincide and partly differ, so that a xor b differs from a, from b, and from a + b. Select the XOR operation code. Take the settle check point and sample result. No other operation, operand role, or boundary value is varied.
Support/witness path: none: the focal behavior is directly observable on the result port after the settle check point; no support sequence is needed.
Public observations: result after the 1 ns settle check point equals the bitwise XOR of the driven a and b, and contains only '0' and '1' bits.
Forbidden: Do not use a zero operand, since XOR with zero only passes the other operand through and does not show combined-operand behavior.; Do not use all-ones operands or one-hot sweeps; those belong to the operand-sensitivity and AND-lane classes.; Do not vary alu_op to any other code in this case.; Do not use undefined selector codes.; Do not drive shift amounts or comparison-specific operands.; Do not access internal signals, hierarchy, or intermediate values.; Do not write hex, binary, or instruction-word literals in the stimulus description.

## Publica — incremento 2

Behavior: alu_op selects SUB, and result equals a minus b modulo 2^32 for an ordinary non-wrapping subtraction.
Coverage gap: SUB operation: subtraction of two operands with no wrap, where a is greater than b and the result is a positive value that is not equal to ADD or XOR of the same operands (strategy T1 selector SUB, and the SUB class of T5/T6 without wrap).
Prerequisites: ADD nominal witness passes (test_alu.py::test_alu_add_smoke), establishing that a fixed a and b pair with alu_op can be driven and sampled at the 1 ns settle point.; XOR nominal witness passes (lote-001-caso-01.py::test_alu_xor_both_operands_nonzero), establishing that a two-operand arithmetic/logic result is observed on result for non-zero operands.
New factor: Subtraction operation selection (SUB distinct from ADD and XOR).
Stimulus: Drive a and b as two unsigned, non-zero operands where a is strictly greater than b and no borrow propagates into the upper bits. Select the SUB operation. Use a scenario class only, not literal values; the test author chooses the concrete values. Sample after the settle check point.
Support/witness path: test_alu.py::test_alu_add_smoke; lote-001-caso-01.py::test_alu_xor_both_operands_nonzero
Public observations: result equals the unsigned difference a minus b, taken modulo 2^32, at the 1 ns settle check point.; result contains only '0' and '1' bits.; result is different from a+b and from a xor b for the same operands, so the observed value cannot come from ADD or XOR.
Forbidden: Undefined selectors 1010 to 1111.; Shift operations (SLL, SRL, SRA) and any b(31 downto 5) variation.; Comparisons SLT and SLTU, including signed/unsigned sign-bit cases.; Wrapping subtraction (borrow out of bit 31) and wrapping addition.; Equal operands and operand role swap for SUB (reserved for later cases).; OR and AND nominal cases (separate later case).; Randomized sweep, settle-only tests, and metamorphic identity checks.; Literal hex values, binary encodings, Python code, clock edges, or test steps in the stimulus description.

## Publica — incremento 3

Behavior: With alu_op selecting OR, result is the bitwise OR of a and b, settled at the 1 ns check point, using all 32 bit positions of both operands.
Coverage gap: OR selection (alu_op 1000) on two non-zero operands with mixed bit overlap, showing the result is bitwise OR and not XOR, ADD, or a pass-through of either operand. Currently only ADD (smoke) and XOR (lote-001-caso-01) have public-port witnesses in the T1 selection class.
Prerequisites: Passing smoke witness: a driven ADD vector produces the expected result at the settle check point (establishes ALU result observation through public ports).; Passing lote-001-caso-01 witness: a driven XOR vector with two non-zero mixed operands produces the bitwise result at the settle check point (establishes that a logic operation on two non-zero operands is observable and distinguishable from ADD).
New factor: OR selector function
Stimulus: Drive alu_op to the OR selector with two non-zero operands whose set bits partly coincide and partly differ, so that OR, XOR, ADD and each operand alone give pairwise distinct expected results. Settle, then sample result.
Support/witness path: none: the focal OR behavior is directly observable on result after the settle check point; no support sequence is needed.
Public observations: result equals the bitwise OR of the two driven operands at the 1 ns settle check point.; result contains only '0' and '1' bits for these defined inputs.; the expected OR value differs from each operand, from their XOR, and from their ADD, so the observation cannot be satisfied by a pass-through or by another selected operation.
Forbidden: Zero or all-ones operands, which make OR indistinguishable from a pass-through and fail to show lane sensitivity.; Reusing the XOR case operands or any case whose causal relation is already witnessed (XOR or ADD selection).; Undefined selectors (1010 to 1111), SLL/SRL/SRA shift behavior, comparisons, SUB wrap, and AND-specific lane sweeps; these are separate gaps.; Binary literals, long bit-string literals, instruction encodings, clock or reset steps, and internal signal access.; Requiring a CPU-level or instruction-level witness for the alu_op encoding.

## Publica — incremento 4

Behavior: Selecting AND yields a result whose bit is one only where both a and b have that bit set, and zero elsewhere.
Coverage gap: AND operation (alu_op selector for bitwise AND) with a mixed-overlap operand pair, as a control class of the T1 operation-selection and T5 logic-operation classes
Prerequisites: Operation selection of XOR and OR with mixed operands already has passing public-port witnesses (lote-001 and lote-003).; Settle-point sampling of result after an input change at 1 ns is already witnessed by the passing cases.
New factor: AND selection
Stimulus: Drive both operands with non-zero, partially overlapping bit patterns in which some bit positions are set in both operands, some in only one, and some in neither. Select the AND operation. The operand pair must be distinct from the operands used in the XOR and OR witnesses, and the expected result must differ from both operands, from the XOR result, from the OR result and from the ADD result of the same pair.
Support/witness path: none required; the combinational settle behavior is already witnessed by lote-001 and lote-003, so no support sequence is needed
Public observations: result after the 1 ns settle point equals the bitwise AND of a and b; result contains only '0' and '1' bits
Forbidden: Do not use undefined alu_op selectors (1010 to 1111); they are unallocated encodings with no legal witness and must not be selected as a gap.; Do not use zero operands or a zero result, because they cannot show lane sensitivity for AND.; Do not use all-ones or one-hot operand sweeps; that is homogeneous enumeration and belongs to a later case.; Do not repeat the OR or XOR causal relation with different literals; the AND case must check its own bit-intersection relation.; Do not combine AND with shift, comparison, wrap or settling-change behavior in the same case.; Do not include hexadecimal literals, binary encodings, instruction words, Python, Cocotb code, clock edges or test steps in this plan.


## Publica — incremento 1

Behavior: Verify that the equality class evaluates distinct operands symmetrically (BEQ deasserts taken while BNE asserts taken), distinguishes operands differing by a single LSB or MSB bit, and handles all-zero equal operands.
Coverage gap: Inequality branch evaluation (BNE) with unequal bit-vector operands, including equal-zero and single-bit LSB/MSB boundary differences
Prerequisites: test_branch_unit_smoke: BEQ asserts taken on equal non-zero operands
New factor: inequality evaluation of distinct operand bit-vectors via BNE
Stimulus: Apply equality and inequality branch condition selectors across equal zero operands, distinct non-zero operands, pairs differing only at the least-significant or most-significant bit, and operand-swapped distinct pairs.
Support/witness path: Direct observation of the combinational taken output port after driving rs1_data, rs2_data, and funct3; no support sequence required.
Public observations: taken is 0 for BEQ and 1 for BNE on distinct non-zero operands regardless of operand order; taken is 1 for BEQ and 0 for BNE on equal all-zero operands; taken is 0 for BEQ and 1 for BNE on operand pairs differing only at bit 0 or bit 31
Forbidden: Do not test reserved funct3 encodings; Do not combine signed or unsigned relational branch selectors into this case; Do not access internal DUT signals or hierarchy

## Publica — incremento 2

Behavior: Combinational two's-complement signed relational comparison via the signed branch selectors driving the public taken output.
Coverage gap: Signed relational branch class (BLT, BGE) covering equal operands, same-sign ordering, opposite-sign extrema, single-bit boundaries, and operand-swap asymmetry.
Prerequisites: Equality and inequality comparison on public ports across equal, distinct, single-bit boundary, and swapped operands
New factor: Two's-complement signed relational branch evaluation
Stimulus: Apply the signed less-than and signed greater-or-equal branch selectors across distinguishable operand pairs: equal zero, equal alternating non-zero bits, two distinct non-negative values, two distinct negative values, opposite-sign minimum-negative against maximum-positive extrema, opposite-sign small magnitudes, least-significant and most-significant single-bit differences, and each distinct pair in swapped operand order.
Support/witness path: Direct combinational witness through the public rs1_data, rs2_data, funct3, and taken ports without indirect support sequences.
Public observations: taken is high for signed less-than strictly when signed rs1_data is less than signed rs2_data, including opposite-sign extrema without overflow distortion, and low for equal or greater signed pairs.; taken is high for signed greater-or-equal whenever signed rs1_data is greater than or equal to signed rs2_data, matching the logical complement of signed less-than across every pair.; Swapping any pair of distinct operands inverts taken for both signed relational selectors.
Forbidden: Do not select or test reserved branch selector encodings lacking legal RV32I assembly witnesses.; Do not combine unsigned relational branch selectors into this case.; Do not inspect internal signals or assume clock edges.

## Publica — incremento 3

Behavior: branch_unit must interpret rs1_data and rs2_data as 32-bit unsigned integers when funct3 selects BLTU or BGEU, asserting taken for BLTU when rs1_data < rs2_data unsigned and for BGEU when rs1_data >= rs2_data unsigned, producing complementary results and inverting both predicates when distinct operands are swapped.
Coverage gap: Unsigned 32-bit relational branch predicates (BLTU and BGEU) including sign-bit divergence from signed ordering, operand-swap asymmetry, and bit-boundary sensitivity.
Prerequisites: Equality and inequality branch predicates (BEQ and BNE) over equal and single-bit-differing operands; Signed two's-complement relational branch predicates (BLT and BGE) over equal, same-sign, opposite-sign extrema, and swapped operands
New factor: Unsigned 32-bit relational branch predicate evaluation (BLTU, BGEU)
Stimulus: Exercise the unsigned relational branch selectors (BLTU and BGEU) across distinguishable operand pairs: equal zero and equal non-zero alternating-bit operands, ordered non-negative pairs, ordered high-MSB pairs, opposite-sign extrema and small-magnitude pairs where unsigned ordering diverges from signed ordering, single-bit differences at LSB, middle-bit, and MSB positions, and swapped operand orders for all distinct pairs.
Support/witness path: Direct combinational observation on the public ports: apply each operand pair and unsigned relational funct3 selector on the inputs and observe taken on the output.
Public observations: taken is high for BGEU and low for BLTU on equal zero and equal non-zero operands; taken is high for BLTU and low for BGEU when rs1_data is strictly less than rs2_data as an unsigned 32-bit integer, including when rs1_data has MSB zero and rs2_data has MSB one; BLTU and BGEU produce complementary taken outputs on every operand pair; Swapping any distinct operand pair inverts both BLTU and BGEU outputs
Forbidden: Do not inspect or depend on internal signals or component hierarchy; Do not test reserved funct3 selectors; Do not reference undeclared clock or reset ports; Do not repeat BEQ, BNE, BLT, or BGE cases already covered

## Publica — incremento 4

Behavior: When funct3 selects either of the two reserved branch encodings, taken must remain deasserted for equal operands, strictly ordered same-sign operands, and opposite-sign operands in both operand orders.
Coverage gap: Reserved branch condition selectors (funct3 reserved control class) forcing taken to deassert across all operand relations
Prerequisites: Equality and inequality branch predicates (BEQ, BNE) verified across equal and distinct operands; Signed relational branch predicates (BLT, BGE) verified across equal, same-sign, and opposite-sign operands; Unsigned relational branch predicates (BLTU, BGEU) verified across equal, same-sign, and opposite-sign operands
New factor: reserved branch selector suppression
Stimulus: Drive both reserved branch condition selector encodings across representative operand pairs covering all-zero equality, non-zero equality, same-sign strictly ordered operands, and opposite-sign extrema in both forward and swapped operand orders.
Support/witness path: Direct combinational observation on the public taken port with no support sequence required.
Public observations: taken outputs logic zero for the first reserved selector across equal, same-sign ordered, and opposite-sign operand pairs in both orders; taken outputs logic zero for the second reserved selector across equal, same-sign ordered, and opposite-sign operand pairs in both orders
Forbidden: Do not access internal signals or component hierarchy; Do not rely on clock edges, reset, or sequential state; Do not re-test defined equality, signed relational, or unsigned relational funct3 selectors as the focal behavior; Do not omit either reserved selector encoding or test only equal operands


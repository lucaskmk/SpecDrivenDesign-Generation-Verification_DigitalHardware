## Publica — incremento 1

Behavior: With the same operands as the passing BLT witness, selecting the unsigned less-than condition must yield taken = '0', because the unsigned interpretation of rs1 (bit 31 set) is greater than rs2.
Coverage gap: Signedness isolation (Test strategy step 4; Edge case 2, unsigned half): the unsigned ordering must be evaluated on the R_split sign-boundary pair P5, where the signed ordering already has a witness.
Prerequisites: Smoke test test_branch_unit_blt_signed_sign_boundary passes: P5 with the signed less-than selector yields taken = '1' (witness of the R_split class and of the signed interpretation).; Combinational settling with one short time step and sampling of taken is already established by the passing smoke test.
New factor: Signedness interpretation of the ordering condition (unsigned instead of signed), with operands held fixed.
Stimulus: Support: reuse the passing scenario class of the signed sign-boundary pair (left operand with only the sign bit set, right operand a small positive value), which is the shortest established witness. Focal stimulus: keep both operands identical and change only the selector to the unsigned less-than form of the same ordering family. Drive all inputs to defined '0'/'1' values before the single settling step.
Support/witness path: test_branch_unit_blt_signed_sign_boundary (passing smoke test; establishes that the same operand pair under the signed less-than selector gives taken = '1').
Public observations: taken after one combinational settling step, with rs1_data, rs2_data and funct3 as the only varied inputs.; taken must be '0' for the unsigned less-than selector on this operand pair.; Optional consistency check within the same case: the unsigned greater-or-equal selector on the same pair must yield '1'. This is a necessary complement of the same focal behavior, not a separate behavior.
Forbidden: Do not count the signed less-than behavior as newly covered; it is support only.; Do not use clock edges, reset, or internal signals or hierarchy (dut._...).; Do not drive reserved funct3 encodings or any metavalue on inputs.; Do not repeat the signed less-than causal relation with different literals.; Do not add operand-order, equality, or reserved-encoding checks in this case.; Do not write binary strings, long binary literals, or repeated bit strings; use hexadecimal integers only in Python assertions.; Do not express stimulus as instruction words or assembly encodings; the component is driven only by its own ports.

## Publica — incremento 2

Behavior: With funct3 selecting BEQ, taken resolves to '1' when the two operands are bit-for-bit equal.
Coverage gap: Identical operands under the equality branch condition: BEQ must yield taken = '1' when rs1_data and rs2_data carry the same defined pattern. No current witness covers the R_eq class.
Prerequisites: Driving defined '0'/'1' values on all three inputs and sampling taken after one settling step (witnessed by the smoke test and the approved BLTU/BGEU case).; Sampling taken as a resolved 0/1 value on an unequal-operand signed or unsigned case (witnessed by the smoke test and the approved case).
New factor: operand equality under the BEQ selector
Stimulus: Both rs1_data and rs2_data hold the same defined 32-bit pattern that has no sign-boundary bit set, with the equality selector applied. Operands are equal and nonzero, so this is the nominal R_eq case, not a sign or zero boundary.
Support/witness path: none
Public observations: taken after settling, for the equal-operand BEQ vector, must be '1'.
Forbidden: Do not vary funct3 to BNE, reserved encodings, or any other selector in this case.; Do not swap operand order or introduce unequal operands.; Do not use the sign-bit-set boundary pattern; it is a separate edge case.; Do not use internal signals, hierarchy access, or clock edges.; Do not drive or sample metavalues.; Do not write binary literals, long bit strings, or instruction words.

## Publica — incremento 3

Behavior: BNE on identical operands is not taken (taken = '0'), i.e. the negated equality selector inverts the BEQ result for equal operands.
Coverage gap: Edge case 1 (identical operands) for the negated equality form: BNE must yield taken = '0' when rs1_data and rs2_data are equal. No passing witness covers this.
Prerequisites: Passing BEQ equal-operand witness (lote-002-caso-01: identical operands, taken = '1'). Combinational settling and sampling by a single Timer step are already established by the passing suite.
New factor: Negated equality selector (funct3 bit 0) on identical operands.
Stimulus: Support: reuse the identical-operand, non-sign-boundary pattern from the BEQ equal-operand witness and observe BEQ taken = '1' as the support transaction. Focal: keep the operand pair unchanged and change only the selector to the negated member of the same equality pair, then observe taken. Do not change operand values between the two observations.
Support/witness path: lote-002-caso-01.py :: test_branch_unit_beq_equal_operands_nominal (BEQ, identical operands, taken = '1'). Support only; the BEQ-taken behavior is not counted as newly covered.
Public observations: taken on the focal BNE observation must be '0' (metavalue-free, defined inputs); taken on the support BEQ observation must be '1' (asserted only to witness the operand pair is equal under the same settling)
Forbidden: Reserved funct3 encodings (010, 011) as coverage gap or focal stimulus; Any operand pair other than the identical pair of the BEQ witness (no new operand pairs, no unequal pairs); Metavalue or undriven inputs ('U', 'X', 'Z', '-', 'W', 'L', 'H'); Clock edges, reset or sequential timing; only one settling step is allowed; Hierarchy or internal signal access (dut._...); Counting the support BEQ behavior as newly covered evidence; Hex literals, binary encodings, or Python code in the plan; Repeating the BLT/BLTU/BGEU split-pair causal relation under a different name

## Publica — incremento 4

Behavior: With rs1_data equal to rs2_data and both operands within the non-sign-boundary range (bit 31 clear, nonzero), the signed greater-or-equal condition selected by BGE holds, so taken = '1'.
Coverage gap: BGE (funct3 101) signed non-strict ordering on equal operands, the edge case where `>=` must return '1' while the strict signed ordering would return '0'. No passing witness exercises the BGE selector at all, and Edge case 1 is not covered for it.
Prerequisites: Only passing component ports are needed: the settle-and-sample pattern already witnessed by the smoke test and the equal-operand class witnessed by lote-002 (BEQ, equal operands, taken = '1'). No support transaction is required, because the focal observation is directly observable on taken.
New factor: Non-strict signed ordering selector (BGE) on the equality boundary.
Stimulus: Scenario class: a single operand pair with rs1_data equal to rs2_data, both in the positive signed range and away from the sign boundary. Select the BGE branch condition once, settle, and sample taken. Single observation, no prior state.
Support/witness path: none
Public observations: taken, sampled after one combinational settling step, equals '1' for BGE on equal operands.; Both operand ports still carry the driven equal values at the sample point, so the observed result is for the intended inputs.
Forbidden: Do not reuse the BEQ/BNE negation relation as the focal behavior; the new behavior is the selector family ordering, not the equality flip.; Do not combine the equal-operand case with the sign boundary (0x80000000) or with reserved encodings; those are separate edge cases.; Do not add a second funct3 or operand order in the same case.; Do not use binary encodings, instruction words, hex literals, Python, Cocotb calls, clock edges, or test steps in this plan.; Do not select reserved or illegal funct3 values as the coverage gap.


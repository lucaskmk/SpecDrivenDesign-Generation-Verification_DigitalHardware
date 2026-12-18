## Publica — incremento 1

Behavior: When is_branch='0', taken is '0' regardless of funct3 and operand values.
Coverage gap: Masking dominance: is_branch='0' must force taken='0' even when funct3 selects a valid condition and the operands satisfy it.
Prerequisites: Public ports rs1_data, rs2_data, funct3, is_branch, taken are available.; Existing passing test test_equal_operands_taken provides a witness that with is_branch='1' and the equality funct3, equal operands yield taken='1'.
New factor: is_branch='0' masking
Stimulus: Reuse the operand pair and funct3 from the existing equality-taken witness, but drive is_branch='0' and observe taken='0'.
Support/witness path: The existing test test_equal_operands_taken establishes the baseline taken='1' for the same operands and funct3 with is_branch='1'; this case changes only is_branch to '0'.
Public observations: taken is '0' when is_branch='0' even though the operands and funct3 would otherwise satisfy the condition.
Forbidden: Do not change funct3 or operands from the baseline witness.; Do not require a clock edge, reset, or internal signals.; Do not assume taken is '0' at time zero without applying the input vector.

## Publica — incremento 2

Behavior: taken='1' when is_branch='1', the inequality selector is chosen, and the two operands differ in the most significant bit.
Coverage gap: inequality condition (funct3 selecting BNE) with is_branch='1' is not witnessed; the suite only evidences equality taken and is_branch masking.
Prerequisites: combinational drive of rs1_data, rs2_data, funct3, and is_branch; the existing equality-taken and masking witnesses establish basic operation.
New factor: inequality selector produces taken='1' for unequal operands.
Stimulus: Apply is_branch='1' and the inequality selector, with two 32-bit operands that differ only in the most significant bit (one has the sign bit set, the other does not). Observe taken='1'.
Support/witness path: Drive the same two operands with the equality selector and is_branch='1' and observe taken='0' to establish that the operands are unequal and that the equality selector correctly reports not-taken. This support observation is not counted as new coverage.
Public observations: taken for the inequality selector and for the equality selector on the same unequal operands.
Forbidden: reserved funct3 encodings, clock or reset stimulus, internal signals, instantiation of an enclosing CPU.

## Publica — incremento 3

Behavior: taken is '0' when is_branch='1', funct3 selects inequality, and rs1_data equals rs2_data.
Coverage gap: The inequality condition's false case: with is_branch='1' and funct3 selecting the inequality condition, an operand pair with rs1_data equal to rs2_data has no public-port witness. The current suite only checks inequality taken when operands differ.
Prerequisites: Existing passing witness for funct3 selecting inequality with unequal operands (taken='1') and for is_branch='1' with the equality selector.
New factor: False case of the inequality selector (operands equal).
Stimulus: With is_branch asserted, apply a funct3 value selecting the inequality condition and an operand pair whose two 32-bit values are equal; observe taken.
Support/witness path: None; the focal behavior is directly observable by driving the four inputs and observing taken after the combinational delay.
Public observations: taken must be '0' when is_branch='1', funct3 selects inequality, and rs1_data equals rs2_data.
Forbidden: Do not use reserved funct3 values; do not require internal signals; do not enumerate multiple operand pairs or bits; do not use clock or reset.

## Publica — incremento 4

Behavior: When is_branch='1' and funct3 selects signed less-than, taken is '1' if signed(rs1_data) < signed(rs2_data). With rs1_data negative and rs2_data zero, signed comparison holds, so taken must be '1'.
Coverage gap: Ordering-class selectors (funct3 "100"–"111") have no witness; specifically, the signed less-than condition at the sign boundary (negative vs zero) is untested.
Prerequisites: The four input ports are driven directly; equality/inequality selectors and is_branch masking already have passing witnesses, so the branch-enable and selector pathways are established.
New factor: Signed less-than ordering-class selector interprets the sign bit.
Stimulus: Present is_branch high and select the signed less-than branch condition; set rs1_data to the most-negative signed value and rs2_data to zero, so the signed condition is true while the unsigned condition is false; observe taken.
Support/witness path: None; the focal behavior is directly observable by driving the four inputs and sampling taken after combinational settling.
Public observations: taken is '1' for the signed less-than selector with negative rs1 and zero rs2; this value would be '0' under an unsigned less-than interpretation, distinguishing the signed ordering class.
Forbidden: Do not use reserved or illegal funct3 encodings; do not read internal signals; do not add clock or reset; do not test multiple selectors in this case.


## Publica — incremento 1

Behavior: With the canonical MUL selector, result equals the low 32 bits of the exact product, with the upper product bits discarded.
Coverage gap: T7 product-half selection, low-half class: no passing test witnesses MUL returning P[31:0]. The current suite only observes a high-half result, through MULHSU with all-ones operands.
Prerequisites: The existing passing test test_mulhsu_all_ones shows that the public inputs drive a combinational multiplication and that result can be observed after settling.
New factor: Selection of the low product half
Stimulus: Apply one MUL operation to two nonnegative operands whose exact product exceeds 32 bits and has different, nonzero low and high halves. The normative edge-case row E14 is suitable. Because both operands are nonnegative, signedness is not a factor.
Support/witness path: None required: funct3, op_a and op_b are driven directly, and the focal behavior is directly observable on result after combinational settling.
Public observations: result equals the MUL value listed for the chosen edge-case row, compared over all 32 bits.; The expected low half differs from the high half of the same product, so returning the wrong half fails the check.
Forbidden: Accessing internal signals or hierarchy; Using or assuming a clock, reset, handshake or stored state; Using operands with bit 31 set, which would introduce signedness as a second factor; Using operands whose low and high product halves are equal; Adding checks for MULH, MULHU, the ignored funct3(2) bit or operand swapping to this case; Repeating the existing MULHSU all-ones case with different literals; Exhaustive or randomized enumeration of operands; Driving metavalues

## Publica — incremento 2

Behavior: MULHU interprets a multiplicand with its most significant bit set as an unsigned magnitude, so the high product half is the small nonnegative upper part of the unsigned product, not a sign-filled value.
Coverage gap: T4 / Operations table, MULHU class: no passing case shows op_a interpreted as unsigned. The suite covers only MULHSU high-half selection (signed op_a, unsigned op_b) and MUL low-half selection. MULHU is never exercised.
Prerequisites: High product half selection is witnessed by test_mulhsu_all_ones.; Unsigned interpretation of op_b is witnessed by test_mulhsu_all_ones, whose expected value would differ if op_b were signed.; Signed interpretation of op_a under MULHSU is witnessed by test_mulhsu_all_ones, which provides the contrasting signedness class.; Low and high product halves are distinguished by test_mul_returns_low_product_half.
New factor: Unsigned interpretation of op_a
Stimulus: Select the canonical MULHU operation once, with a near-zero negative bit pattern on op_a and a small positive value greater than one on op_b, as in edge-case row E12. Because op_b is nonnegative, its signedness cannot affect the result, and any difference from the sign-filled high half comes only from how op_a is interpreted.
Support/witness path: None required. The behavior is directly observable on result after combinational settling, with funct3, op_a and op_b all driven to defined values.
Public observations: result equals the exact 32-bit high half of the unsigned-by-unsigned product, matching the MULHU column of edge-case row E12.; The expected value differs from the sign-filled high half that a signed op_a would produce, and from the low product half, so either error is visible on result.
Forbidden: Accessing internal signals, extended operands or the full-width product inside the DUT.; Using a clock, a reset or any port not declared by the entity.; Driving metavalues on any input.; Using an op_b with its most significant bit set, which would add op_b signedness as a second factor.; Adding MULH, operand swapping, noncanonical funct3 values or selector-transition checks to this case.; Repeating the existing MULHSU all-ones or MUL low-half relations with different literals.; Exhaustive, cross-product or randomized enumeration.

## Publica — incremento 3

Behavior: MULH interprets a negative-pattern op_b as a signed value, so a small positive op_a times a small-magnitude negative op_b returns the sign-filled high half of the exact negative product.
Coverage gap: MULH has no witness. No passing test shows op_b interpreted as signed when the high product half is selected (Test strategy T5, edge-case row E11, MULH column).
Prerequisites: High-half selection with a signed op_a and an unsigned op_b is witnessed by test_mulhsu_all_ones.; Low-half selection, distinct from the high half, is witnessed by test_mul_returns_low_product_half.; High-half selection with an unsigned op_a and a nonnegative op_b is witnessed by test_mulhu_treats_op_a_as_unsigned.
New factor: Signed interpretation of op_b
Stimulus: Select the canonical MULH operation with a small positive op_a and a small-magnitude negative-pattern op_b, as in edge-case row E11. Because op_a is nonnegative, its signedness cannot affect the result. The signed and unsigned interpretations of op_b must give different high halves, and the low half must differ from the expected high half.
Support/witness path: None needed. The behavior is directly observable on result after combinational settling, with funct3, op_a and op_b all driven to defined values.
Public observations: result equals, in all 32 bits, the high half of the exact signed-by-signed product, which is the sign-filled value listed for MULH in row E11.
Forbidden: Using a negative-pattern op_a, which would add op_a signedness as a second factor; Asserting MUL, MULHSU or MULHU results in this case; Setting funct3 bit 2 or testing that it is ignored; Swapping operands or checking commutativity; Sweeping operands, enumerating the edge-case table or using random stimulus; Accessing internal signals or hierarchy; Using a clock or reset, or assuming either exists; Driving metavalues on any input

## Publica — incremento 4

Behavior: MULHSU interprets op_a as signed and op_b as unsigned, so with asymmetric operands the high product half depends on which port carries the negative-pattern value.
Coverage gap: T6 operand roles for MULHSU: no passing test shows that op_a is the signed operand and op_b the unsigned one. The only MULHSU witness uses identical operands, so an implementation with the two roles exchanged would still pass.
Prerequisites: MULHSU selection and high-half output are witnessed by test_mulhsu_all_ones, whose result differs from those of MUL, MULH and MULHU for the same operands.; Low-half versus high-half selection is witnessed by test_mul_returns_low_product_half and the high-half tests.; Unsigned interpretation of op_a is witnessed under MULHU by test_mulhu_treats_op_a_as_unsigned.; Signed interpretation of op_b is witnessed under MULH by test_mulh_treats_op_b_as_signed.
New factor: Binding of MULHSU signedness to operand position
Stimulus: Apply one MULHSU operation using its canonical selector, with a small-magnitude negative pattern on op_a and a small positive value greater than one on op_b, as in the normative edge-case row that has this operand arrangement. The operands must make the correct high half differ from the high half obtained if the signed and unsigned roles were exchanged.
Support/witness path: None required. The behavior is directly observable on result after combinational settling of a single operation.
Public observations: result equals the sign-filled high half of the small negative product, as listed in the MULHSU column of the chosen normative edge-case row.; result therefore differs from the small nonnegative high half that exchanged operand roles would produce.
Forbidden: Accessing internal signals, extended operands or the full internal product; Using a clock, reset or any undeclared port; Using equal operands or operands whose MULHSU result is unchanged by exchanging roles; Adding checks for other operations, the ignored selector bit, sweeps or randomized comparison; Driving metavalues; Modifying or weakening existing tests


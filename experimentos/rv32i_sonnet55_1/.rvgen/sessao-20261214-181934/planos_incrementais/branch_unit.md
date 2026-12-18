## Publica — incremento 1

Behavior: With a branch condition that is true for the current operands and funct3, taken is 1 while is_branch=1. Changing only is_branch to 0 forces taken to 0. Restoring is_branch=1 returns taken to 1.
Coverage gap: Gate (is_branch): no witness yet that clearing is_branch forces taken to 0 when the selected condition is true. The suite only checks is_branch=1.
Prerequisites: The existing smoke test shows taken=1 for BLT when rs1 is signed-less than rs2 (the SLT_UGT operand class) with is_branch=1. This is the true-condition baseline.
New factor: is_branch gate value
Stimulus: Support: reuse the smoke baseline of BLT on the signed-less, unsigned-greater operand pair with is_branch=1. Confirm taken=1 only as the precondition. Focal: hold rs1_data, rs2_data and funct3 fixed and change only is_branch to 0. Then change only is_branch back to 1.
Support/witness path: Baseline BLT taken=1 on the SLT_UGT pair with is_branch=1, as in the existing smoke test. It is re-observed here as support and not counted as new coverage.
Public observations: taken is 1 with is_branch=1 (support).; After the settling delay with only is_branch changed to 0, taken is 0 although the BLT condition is still true.; After the settling delay with only is_branch restored to 1, taken is 1 again.
Forbidden: Changing funct3 or either operand in this case.; Sweeping funct3 or operand classes.; Testing funct3 010 or 011 (Group N).; Using a clock, reset, or any internal signal.; Sampling taken in the same instant as the stimulus change.; Selector decode, operand order, or equality checks, which belong to later cases.

## Publica — incremento 2

Behavior: With is_branch = 1 and the operand pair held fixed at signed-less / unsigned-greater (rs1 = 0x80000000, rs2 = 0x00000001), BLTU (funct3 = 0x6) must give taken = 0. The same pair already gives taken = 1 for BLT, so the unit must interpret the operands as unsigned when funct3 selects BLTU.
Coverage gap: Selector decode (strategy item 1) and signed versus unsigned (item 3): no public-port witness yet that funct3 selects the unsigned comparison. The suite only exercises funct3 = BLT, so a unit that decodes BLT and BLTU the same way would still pass.
Prerequisites: Existing passing witnesses: BLT taken for this operand pair with is_branch = 1 (smoke test), and the gate test, which shows taken follows the selected condition when is_branch = 1.
New factor: funct3 selects the unsigned less-than comparison (BLTU) instead of the signed one (BLT)
Stimulus: Support: drive the same signed-less / unsigned-greater operand pair with is_branch = 1 and funct3 = BLT, and confirm taken = 1 as the baseline. This repeats the existing witness and does not count as new coverage. Focal: change only funct3 to BLTU, leaving both operands and is_branch fixed, and let the combinational output settle. Assert taken = 0.
Support/witness path: BLT baseline on the signed-less / unsigned-greater pair (taken = 1), then only funct3 changes to BLTU.
Public observations: Only the taken output, sampled after the inputs settle. Expected taken = 1 for the BLT baseline, then taken = 0 for BLTU on the identical operands with is_branch = 1.
Forbidden: Do not change operands or is_branch in the focal step. Do not sweep all funct3 values, equality classes, reserved funct3 values, swapped operands, single-bit flips or random vectors. Do not probe internals. Do not count the BLT baseline as new coverage. Do not test X/Z inputs, reset or clocking. Do not use any literal binary strings for the vectors.

## Publica — incremento 3

Behavior: With is_branch=1 and operands that differ, funct3=001 (BNE) makes taken=1. The operand pair is the one already used by the suite, (0x80000000, 0x00000001), so only the selected condition changes.
Coverage gap: Selector decode of funct3=001 (BNE), the bit-exact inequality condition. No existing test selects a funct3 other than BLT (100) and BLTU (110), and no test selects an equality-family condition.
Prerequisites: The BLT-taken witness on the pair (0x80000000, 0x00000001) with is_branch=1 (smoke test), the is_branch gate witness (lote-001), and the funct3 re-selection witness BLT to BLTU (lote-002). All three pass.
New factor: funct3 selects the BNE (001) inequality condition
Stimulus: Hold is_branch at 1 and hold the operands at the existing pair, where rs1 is signed-less and unsigned-greater than rs2. Re-establish the BLT baseline as support only, with taken=1. Then change only funct3 to the BNE encoding. The operands differ, so the inequality condition is true. This is the first witness that a funct3 value from the equality family is decoded to its own condition, and that taken=1 comes from a condition other than a magnitude comparison.
Support/witness path: Support only: drive the existing pair with BLT and is_branch=1 and observe taken=1 on the public port. This repeats the earlier witness and counts as no new coverage. Then change only funct3 and observe taken.
Public observations: After settling, taken=1 for BNE on the differing operands. The BLT baseline taken=1 is a precondition only and is not newly covered.
Forbidden: Do not change the operands or is_branch together with funct3. Do not also test BEQ, BGE, BGEU, the reserved funct3 values 010 and 011, operand swapping, bit flips, or sweeps. Do not use random vectors. Do not use a clock or reset. Do not inspect internal signals. Do not sample taken in the same instant as the stimulus change.

## Publica — incremento 4

Behavior: With is_branch = 1 and rs1_data bit-identical to rs2_data, selecting BEQ (funct3 000) makes taken = 1, the bit-exact equality condition.
Coverage gap: Strategy items 1 and 6, EQ relation class: no existing witness drives equal operands, and BEQ (funct3 000) has never been selected. The existing cases only cover BLT, BLTU and BNE on the unequal pair (0x80000000, 0x00000001), plus the is_branch gate on BLT.
Prerequisites: Smoke test: the taken output responds to a true BLT condition with is_branch = 1.; Gate case: is_branch = 1 exposes the comparison result.; BNE case: funct3 routing is observable on taken for an unequal pair.
New factor: operand relation equal (EQ) evaluated by BEQ
Stimulus: Scenario class: combinational, no clock or reset. Drive both operands with the same distinctive non-trivial 32-bit pattern, such as the EQ example from the contract table. Set funct3 to BEQ and is_branch to 1, wait for settling, then sample taken once. This is a single-focal-behavior case, so do not sweep funct3, flip operand bits, swap operands or toggle the gate. No support sequence is needed, because the existing BLT, gate and BNE witnesses already show the unit is combinational and responds to funct3.
Support/witness path: None needed. A direct drive of the equal operands with BEQ and is_branch = 1 followed by one observation of taken suffices. No support behavior is counted as newly covered.
Public observations: After settling, taken equals 1 for equal operands with funct3 = BEQ and is_branch = 1.
Forbidden: Reserved funct3 values 010 and 011 (Group N).; A full funct3 sweep or other relation classes.; Single-bit-flip or operand-swap checks.; BGE or BGEU on equal operands.; Random or boundary-pair batteries.; Reset, clock or pc usage.; Internal signals or hierarchy access.; Repeating the (0x80000000, 0x00000001) pair as the focal stimulus.; Binary literals.


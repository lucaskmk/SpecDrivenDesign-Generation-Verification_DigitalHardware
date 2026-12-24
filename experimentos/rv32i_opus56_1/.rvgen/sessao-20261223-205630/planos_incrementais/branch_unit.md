## Publica — incremento 1

Behavior: When is_branch is inactive, branch_taken is 0 even though the condition selected by funct3 is true for the current operands.
Coverage gap: Branch qualification: no test yet shows that an inactive is_branch suppresses a condition that is true. The current suite only witnesses BEQ taken with equal operands and is_branch active, so an implementation that ignores is_branch would pass.
Prerequisites: BEQ with equal operands and is_branch active produces branch_taken = 1 (witnessed by test_beq_taken_when_operands_equal)
New factor: Suppression of a true branch condition by an inactive is_branch
Stimulus: Select BEQ with the same equal operand pair as the passing test, hold funct3 and both operands constant, and present the branch qualifier as inactive. Only is_branch differs from the accumulated evidence.
Support/witness path: Support only: with the same funct3 and operands, the active-qualifier condition may be observed as taken to confirm that the comparison is true and that is_branch alone causes the suppression. This repeats existing evidence and is not counted as new coverage. No other support is needed because branch_taken is a public output.
Public observations: branch_taken is 0 after combinational settling while is_branch is inactive, BEQ is selected and the operands are equal; A failure message reports is_branch, funct3, rs1_data, rs2_data, the expected value and the observed value
Forbidden: Accessing internal signals or hierarchy; Using a clock, a reset or any undeclared port; Changing funct3 or the operands between the support observation and the focal observation; Using unequal operands, which would make the not-taken result ambiguous; Using the reserved funct3 selectors; Adding checks for other branch operations, signedness, operand order or operand width in this case; Removing or weakening the existing assertion

## Publica — incremento 2

Behavior: With is_branch active and BEQ selected, branch_taken is 0 when rs1_data and rs2_data are unequal.
Coverage gap: Condition selection, false-condition class: no test shows an active branch being not taken because its operand relation is false. Both existing tests use equal operands with BEQ, so an implementation that ignores the operands and simply forwards is_branch would pass the current suite.
Prerequisites: BEQ with equal operands and an active is_branch is taken (witnessed by test_beq_taken_when_operands_equal).; An inactive is_branch suppresses a true BEQ condition (witnessed by test_inactive_is_branch_suppresses_true_beq_condition), so is_branch must be held active for a not-taken result to be attributed to the operands.
New factor: Operand inequality makes the selected BEQ condition false
Stimulus: Hold is_branch active and the BEQ selector constant. As support, apply equal operands to establish the taken baseline. Then change only rs2_data to a small positive value that differs from rs1_data, and observe the output after combinational settling.
Support/witness path: Support only: the equal-operand BEQ baseline, observed as taken on branch_taken, shows that the later not-taken result is caused solely by the rs2_data change. This baseline is already covered and does not count as new coverage.
Public observations: Support: branch_taken is 1 while the operands are equal, with is_branch active and BEQ selected.; Focal: branch_taken is 0 after only rs2_data changes to make the operands unequal, with is_branch still active and BEQ still selected.
Forbidden: Accessing internal signals or hierarchy, or requiring any particular implementation structure.; Using a clock, a reset, or any port not declared in the entity.; Changing is_branch, funct3 or rs1_data between the support and focal observations.; Selecting any operation other than BEQ, or including reserved funct3 selectors.; Adding ordering, signedness, operand-swap, single-bit sweep or randomized checks to this case.; Claiming the equal-operand baseline or is_branch qualification as newly covered behavior.

## Publica — incremento 3

Behavior: With is_branch active and unequal operands held constant, changing funct3 from BEQ to BNE makes branch_taken go from not taken to taken.
Coverage gap: Condition selection by funct3: no passing test drives any selector other than BEQ, so there is no evidence that funct3 changes which operand relation determines branch_taken.
Prerequisites: An active BEQ with equal operands is taken (test_beq_taken_when_operands_equal).; is_branch qualifies the selected condition (test_inactive_is_branch_suppresses_true_beq_condition).; An active BEQ with unequal operands is not taken (test_beq_not_taken_when_operands_unequal).
New factor: funct3 selection of the BNE relation
Stimulus: Keep is_branch active and hold one pair of unequal operands constant. Apply the BEQ selector as the support baseline, then change only funct3 to the BNE selector.
Support/witness path: Support only: the BEQ selector with the same unequal operands gives a not-taken baseline, already witnessed by the current suite. The focal change to BNE is then observed directly on branch_taken.
Public observations: Support: branch_taken is 0 with the BEQ selector and unequal operands.; Focal: branch_taken is 1 after only funct3 changes to the BNE selector.
Forbidden: Accessing internal signals or hierarchy, or using any port not declared by branch_unit.; Using a clock or reset.; Changing is_branch, rs1_data or rs2_data between the support and focal observations.; Selecting the reserved funct3 encodings.; Adding BLT, BGE, BLTU or BGEU checks, or signedness checks, to this case.; Counting the BEQ support baseline as new coverage.; Enumerating operand values, bit positions or randomized vectors.

## Publica — incremento 4

Behavior: With is_branch active and funct3 selecting BLT, branch_taken is asserted when rs1_data is less than rs2_data, with rs1_data as the left operand.
Coverage gap: Ordering comparison class (Required evidence 3, Operand order): no passing test selects an ordering encoding. Existing witnesses cover only BEQ taken, BEQ not taken, is_branch suppression of a true BEQ, and funct3 selection of BNE for unequal operands.
Prerequisites: An active is_branch lets a true condition reach branch_taken: witnessed by test_beq_taken_when_operands_equal and test_inactive_is_branch_suppresses_true_beq_condition.; branch_taken responds to operand values: witnessed by test_beq_not_taken_when_operands_unequal.; funct3 selects the evaluated condition: witnessed by test_funct3_change_from_beq_to_bne_takes_branch_when_unequal.
New factor: Less-than ordering of rs1_data relative to rs2_data
Stimulus: Hold is_branch active and funct3 at BLT throughout. Use two unequal, small, non-negative operands with clear sign bits, so signed and unsigned interpretations agree. As support, first apply the pair with rs1_data greater than rs2_data. Then, as the focal step, exchange the two operands so that rs1_data is less than rs2_data.
Support/witness path: Support only: BLT with the greater value on rs1_data gives a not-taken baseline on branch_taken. Because the operands are unequal in both arrangements, the change to taken after the exchange can only come from their order, not from inequality. The baseline is not counted as separately covered behavior.
Public observations: Support: branch_taken is 0 after combinational settling when rs1_data is greater than rs2_data under BLT.; Focal: branch_taken is 1 after combinational settling when the operands are exchanged so that rs1_data is less than rs2_data under BLT.
Forbidden: Accessing internal signals or hierarchy, or using any port not declared by branch_unit; Using a clock or reset, or assuming either exists; Using operands with different sign bits, or asserting signed versus unsigned differences; Exercising BGE, BLTU, BGEU, BNE, BEQ or the reserved selectors in this case; Changing is_branch or funct3 between the support and focal steps; Sweeping operand values, bit positions or encodings, or adding randomized stimulus; Claiming the support baseline as new coverage


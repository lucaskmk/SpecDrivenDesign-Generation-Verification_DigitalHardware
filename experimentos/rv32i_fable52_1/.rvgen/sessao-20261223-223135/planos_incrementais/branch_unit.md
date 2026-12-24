## Publica — incremento 1

Behavior: With is_branch asserted and the equality selector (BEQ), operands that differ give taken = 0.
Coverage gap: Condition-false outcome of a defined branch condition: the suite only witnesses taken = 1 (BEQ with equal operands). No test observes taken = 0, so a stuck-at-1 output would pass.
Prerequisites: BEQ with equal operands and is_branch asserted gives taken = 1 (existing smoke test passes)
New factor: Unequal operands under the BEQ selector produce a not-taken result
Stimulus: Purely combinational scenario: drive all four inputs to fully defined values with is_branch asserted and the equality selector unchanged from the existing smoke test. Make the two operands differ, wait a non-zero settle time, then sample taken. Only the operand relation changes from the existing test (equal becomes unequal); the selector and the gating input stay the same.
Support/witness path: None needed: the focal behavior is directly observable on the taken output port.
Public observations: taken is exactly 0 (a defined logic value, not a metavalue) after the settle time when the operands differ under the equality selector with is_branch asserted; The failure message reports rs1_data, rs2_data, funct3, is_branch, expected and observed
Forbidden: Do not access internal signals or hierarchy; use only rs1_data, rs2_data, funct3, is_branch and taken; Do not use a clock or reset; the entity has neither; Do not change funct3 away from the equality selector or deassert is_branch in this case; Do not add ordering, reserved-selector, gating or random sweeps in this case; Do not sample taken before a non-zero settle time or with any input left undriven; Do not remove or weaken the existing smoke test assertion

## Publica — incremento 2

Behavior: With is_branch = '0', taken is '0' even though the selected condition (BEQ with equal operands) holds.
Coverage gap: is_branch gating (Edge case 'Gating', strategy T3): the suite has no sample with is_branch = '0', so nothing shows that taken is forced to '0' when the selected condition is true.
Prerequisites: BEQ with equal operands and is_branch = '1' gives taken = '1' (passing smoke test). This shows the condition is true for the stimulus, so a '0' result is attributable to is_branch alone.
New factor: is_branch driven to '0' while the selected condition is true
Stimulus: Purely combinational scenario: both operands are driven to the same fully defined 32-bit value, funct3 selects the equality condition (BEQ), and is_branch is driven inactive. All four inputs are fully defined and the output is sampled after a non-zero settle time. Relative to the passing smoke test, only is_branch differs.
Support/witness path: None required. The focal behavior is directly observable on the public output taken from the public inputs rs1_data, rs2_data, funct3 and is_branch.
Public observations: taken is exactly '0' (not a metavalue) after the settle time. The failure message reports rs1_data, rs2_data, funct3, is_branch, expected and observed.
Forbidden: Do not access internal signals or hierarchy. Do not use a clock or reset. Do not drive metavalues. Do not change the operands or funct3 class relative to the equal-operand BEQ witness. Do not add other funct3 codes, signed or unsigned ordering checks, or toggle sequences to this case. Do not remove or weaken existing assertions.

## Publica — incremento 3

Behavior: With is_branch asserted and the inequality selector chosen, two operands that differ give taken = '1'.
Coverage gap: Selector class BNE (funct3 = 001) has no witness: every current case uses the BEQ selector, so nothing shows that the selector changes the evaluated condition.
Prerequisites: BEQ with equal operands and is_branch asserted gives taken = '1' (smoke test, passing); BEQ with differing operands and is_branch asserted gives taken = '0' (lote-001-caso-01, passing); is_branch deasserted forces taken = '0' (lote-002-caso-01, passing)
New factor: The inequality selector (BNE) evaluated on differing operands
Stimulus: Purely combinational scenario. Reuse the same differing operand pair class as the approved BEQ not-taken case, keep is_branch asserted, and change only the selector from the equality code to the inequality code. Drive all four inputs to fully defined values and sample taken after a non-zero settle time. The expected value comes from the testbench reference model, computed independently of the DUT.
Support/witness path: None needed: taken is directly observable on the public output port and the component has no state, so no support sequence is required.
Public observations: taken equals '1' for the inequality selector with differing operands and is_branch asserted; taken is exactly a defined logic value, not a metavalue; The failure message reports rs1_data, rs2_data, funct3, is_branch, expected and observed
Forbidden: Do not access internal signals or hierarchy; use only rs1_data, rs2_data, funct3, is_branch and taken; Do not start a clock or drive a reset; the entity has neither port; Do not use the reserved selector codes; Do not combine this with signed or unsigned ordering selectors, is_branch toggling, or selector sweeps; Do not enumerate several operand pairs or walking-bit patterns; use a single representative differing pair; Do not leave any input undriven or at a metavalue before sampling; Do not remove or weaken existing assertions

## Publica — incremento 4

Behavior: With is_branch asserted and funct3 selecting BLT, taken is 1 when rs1_data is less than rs2_data as 32-bit two's-complement integers, even though rs1_data is the larger value when read as unsigned.
Coverage gap: Signed ordering (the BLT selector) has no witness. The current suite only exercises equality (BEQ taken and not taken), inequality (BNE taken) and is_branch gating, so no test observes an ordering comparison or the two's-complement interpretation of the operands.
Prerequisites: Passing witness that an asserted is_branch with a true condition gives taken = 1 (BEQ with equal operands).; Passing witness that funct3 selects a condition other than equality (BNE with differing operands taken).; Passing witness that differing operands are distinguished across the full word (BEQ with differing operands not taken).
New factor: Signed less-than ordering selected by the BLT funct3 code
Stimulus: One purely combinational vector with all four inputs fully defined: is_branch asserted, funct3 set to the BLT selector, rs1_data a negative two's-complement value (most significant bit set) and rs2_data a small positive value. The signed ordering is therefore true while the unsigned ordering of the same pair is false. Sample taken after a non-zero settle time. The expected value comes from the contract's reference model, computed from the driven integers.
Support/witness path: None needed. The focal behavior is observed directly on the taken output from the driven input ports, with no support sequence and no prior state.
Public observations: taken is a defined logic value (exactly 0 or 1) after the settle time.; taken equals 1, matching the reference model for signed less-than with rs1_data as the left operand and rs2_data as the right operand.; The failure message reports rs1_data, rs2_data, funct3, is_branch, expected and observed.
Forbidden: Do not access internal signals or hierarchy; use only rs1_data, rs2_data, funct3, is_branch and taken.; Do not use a clock, a reset or any port not declared in the entity.; Do not sweep several funct3 codes or enumerate several operand pairs; use a single vector with a single focal behavior.; Do not assert BGE, BLTU, BGEU or reserved-selector behavior in this case.; Do not drive metavalues or leave any input undriven before sampling.; Do not derive the expected value from the DUT output.; Do not repeat an equality, inequality or gating relation already witnessed by the suite.


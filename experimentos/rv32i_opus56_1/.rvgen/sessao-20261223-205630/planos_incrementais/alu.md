## Publica — incremento 1

Behavior: With both operands held constant, alu_op alone determines which assigned operation appears on result.
Coverage gap: T1 selector decoding: the suite only witnesses ADD for one operand pair. No evidence shows that alu_op selects any of the other nine assigned operations.
Prerequisites: Passing ADD smoke test: operand_a and operand_b reach result combinationally for the ADD selector, using the operand pair to be reused here.
New factor: Operation selection by alu_op
Stimulus: Hold the operand pair from the existing ADD test (pair P1 of strategy T1) constant and step alu_op through each assigned operation: ADD, SUB, SLL, SLT, SLTU, XOR, SRL, SRA, OR, AND. This pair gives a distinct result for every assigned operation, so any aliased or swapped selector is visible. Only alu_op changes between evaluations.
Support/witness path: None beyond the ADD evaluation already witnessed, which serves as the baseline. The result port observes the focal behavior directly after combinational settling.
Public observations: For each assigned selector, the full 32-bit result equals the value the T1 table requires for pair P1.; The results are pairwise distinct across the ten assigned selectors while operand_a and operand_b remain unchanged.
Forbidden: Accessing internal signals or hierarchy, or using any port other than operand_a, operand_b, alu_op and result; Creating or waiting for a clock or reset; Changing the operands between selector evaluations; Adding operand exchange, arithmetic wrap, shift-amount boundary or masking, or comparison-boundary checks to this case; Including unassigned alu_op values or metavalues; Enumerating or randomizing operands; Removing or weakening the existing ADD test

## Publica — incremento 2

Behavior: With alu_op held constant, exchanging operand_a and operand_b changes the result of each order-sensitive operation (SUB, SLL, SLT, SLTU, SRL, SRA) according to its left and right operand roles, and leaves each commutative operation (ADD, XOR, OR, AND) unchanged.
Coverage gap: T2 Operand roles: every current witness uses one fixed operand assignment, so no test shows how result responds when the two operands exchange positions. SLTU has also only been observed returning zero, which is indistinguishable from an unassigned selector.
Prerequisites: ADD produces the correct combinational result (test_alu_add_smoke).; Each of the ten assigned selectors produces its required result for one constant operand pair (test_alu_selector_decoding_assigned_ops).
New factor: Exchange of operand positions under a constant selector
Stimulus: For each assigned operation, hold the selector constant, apply the distinct operand pair already used by the suite (T1 pair P1), then apply the same two values in exchanged positions (T1 pair P2). Compare each settled result with the normative T1 value for that operand order.
Support/witness path: The original operand order is support only: it re-establishes the already witnessed baseline for each selector. The result port directly exposes the focal behavior after the exchange, so no other support sequence is needed.
Public observations: After the exchange, the full 32-bit result equals the normative T1 pair P2 value for each assigned operation.; For SUB, SLL, SLT, SLTU, SRL and SRA, the result after the exchange differs from the result before it.; For ADD, XOR, OR and AND, the result after the exchange equals the result before it.; SLTU returns exactly one in 32 bits when the exchanged left operand is the smaller unsigned value.
Forbidden: Accessing internal signals or hierarchy, or using any port other than operand_a, operand_b, alu_op and result.; Creating or waiting for a clock or reset.; Applying unassigned selector values in this case.; Adding arithmetic wrap, shift-amount masking, shift boundary or randomized scenarios.; Enumerating operand pairs beyond the original pair and its exchange.; Changing the selector between the two operand orders of the same operation.; Counting the original-order baseline as new coverage.

## Publica — incremento 3

Behavior: Every alu_op value with no assigned operation forces the full 32-bit result to zero, whatever the operands.
Coverage gap: T7 / Rule 7: the unassigned alu_op selector class has no witness. The current suite drives only the ten assigned selectors.
Prerequisites: ADD produces the required nonzero result for the reference operand pair (test_alu_add_smoke); With constant operands, alu_op alone selects the operation for all ten assigned selectors (test_alu_selector_decoding_assigned_ops); Operand order is routed correctly for the reference pair and its exchange (test_alu_operand_role_exchange)
New factor: Selector value belongs to the unassigned class
Stimulus: For each of the six alu_op values the contract lists as unassigned, apply the reference operand pair, the same pair exchanged, and a pair with all bits set in both operands. Immediately before each unassigned selection, select ADD with the reference pair so that result is known to be nonzero. alu_op is driven directly as a public input port of this component, so no RV32I instruction encoding is involved.
Support/witness path: Support only: ADD with the reference operand pair gives its already-proven nonzero result immediately before each unassigned selection. This makes a retained earlier result distinguishable from the required zero. It does not count as new ADD coverage.
Public observations: Support: result equals the known nonzero ADD value before each unassigned selection; Focal: after the inputs settle, all 32 bits of result are zero for each unassigned selector with each operand pair
Forbidden: Accessing internal signals or hierarchy, or using any port not declared by alu; Creating or waiting for a clock, or driving a reset; Driving metavalues on any input; Repeating the assigned-selector decoding or operand-exchange checks as focal behavior; Adding arithmetic wrap, shift boundary, comparison boundary or randomized checks to this case; Treating unassigned alu_op values as RV32I instruction encodings; Omitting any of the six unassigned selectors or comparing only part of result

## Publica — incremento 4

Behavior: ADD returns the sum modulo 2^32: when the unsigned sum exceeds the 32-bit range, the carry out of bit 31 is discarded and result holds only the low 32 bits.
Coverage gap: T3 Arithmetic, ADD with unsigned wrap: no existing case has an ADD whose true sum exceeds the 32-bit range. Both ADD operand orders in the suite produce the same sum with no carry out of bit 31. SUB borrow wrap is already witnessed by the exchanged-operand case.
Prerequisites: ADD selection and a non-wrapping sum are witnessed by test_alu_add_smoke and test_alu_selector_decoding_assigned_ops; ADD operand roles and commutativity are witnessed by test_alu_operand_role_exchange; Settled combinational sampling of result is witnessed by all existing passing cases
New factor: Carry out of bit 31 during ADD
Stimulus: With the ADD selector held constant, apply the declared ADD unsigned-wrap edge case: the all-ones left operand and a right operand of one, so that the carry propagates through every bit position and out of the most significant bit.
Support/witness path: Support only: before the focal stimulus, apply one non-wrapping ADD with a known nonzero sum, so that the wrapped zero result is seen as a change on result. The support sum is not counted as new coverage.
Public observations: After the inputs settle, all 32 bits of result equal the modular sum required by the ADD unsigned-wrap edge case, which is zero; The nonzero support sum is visible on result immediately before the focal stimulus
Forbidden: Accessing internal signals or using any port other than operand_a, operand_b, alu_op and result; Creating or waiting for a clock or reset; Expecting a carry, overflow or saturation indication; Adding SUB, shift, comparison, bitwise or unassigned-selector checks to this case; Adding signed-overflow, per-bit carry sweep or randomized checks to this case; Driving metavalues on any input


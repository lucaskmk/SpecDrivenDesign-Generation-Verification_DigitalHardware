## Publica — incremento 1

Behavior: PASS_B routes the b operand unchanged to result
Coverage gap: PASS_B operation has no concrete public-port witness in the current suite
Prerequisites: None; the ALU is purely combinational with no state, so no prior case is required
New factor: PASS_B routing
Stimulus: Drive alu_ctrl to the PASS_B selector with a nonzero b and an arbitrary a, then allow combinational settling
Support/witness path: Direct public ports only: a, b, alu_ctrl as inputs and result as output; no support sequence or internal observation is needed
Public observations: result equals b
Forbidden: Do not use reserved alu_ctrl codes as the gap; do not make zero, lt_signed, or lt_unsigned the focal assertion; do not require internal signals; do not enumerate all b values; do not count this as covering ADD or SUB

## Publica — incremento 2

Behavior: zero flag is '1' exactly when the result word is all zero and '0' otherwise
Coverage gap: zero flag output has no asserted public-port witness; the current passing tests assert only result for ADD wrap-around and PASS_B routing
Prerequisites: public result port already has a passing witness for an all-zero result via the ADD wrap-around smoke test; public result port already has a passing witness for a nonzero result via the PASS_B case; ADD control class is already covered and can be used as support without counting it as new coverage
New factor: zero flag output polarity derived from the result word
Stimulus: Combinational scenario class using the already-covered ADD selector with two operand pairs in the same control class: one pair whose sum is the all-zero word by modulo-2^32 wrap, and one pair whose sum is nonzero; observe the zero port for each
Support/witness path: ADD result behavior is support only and is already passing; the all-zero result relation is the existing smoke witness, and the nonzero contrast is produced only to observe the zero port. The new assertions are limited to the zero output and do not count ADD or PASS_B as newly covered
Public observations: zero = '1' when the result word is all zero; zero = '0' when the result word is nonzero
Forbidden: do not assert lt_signed or lt_unsigned; do not introduce a new alu_ctrl operation or reserved code; do not count ADD or PASS_B as newly covered; do not use implementation internals; do not enumerate all operations or use hex/binary literals in the stimulus description

## Publica — incremento 3

Behavior: For the AND selector, result is the bitwise AND of a and b
Coverage gap: Bitwise logical class has no public-port witness; specifically the AND operation result is unobserved
Prerequisites: Public combinational interface with all inputs driven to defined values, already exercised by the passing ADD, PASS_B, and zero-flag tests; No state, reset, or prior case is semantically required
New factor: AND bitwise operation
Stimulus: Drive the AND selector with two 32-bit operands that share some but not all bits, chosen so their bitwise AND is nonzero and differs from both operands; allow combinational settling
Support/witness path: None; direct public-port combinational observation by driving a, b, and alu_ctrl and sampling result after settling
Public observations: result equals the bitwise AND of the two driven operands; result is nonzero and is not equal to either driven operand
Forbidden: Do not assert lt_signed or lt_unsigned as newly covered; Do not combine OR or XOR into the same case; Do not use reserved alu_ctrl codes or reserved/illegal encodings as the coverage gap; Do not access internal signals or require implementation details; Do not repeat the ADD wrap-around or PASS_B routing causal relation

## Publica — incremento 4

Behavior: With the OR selector active, result is the bitwise OR of a and b, and zero reflects that nonzero result.
Coverage gap: Bitwise OR operation under the normative OR selector still lacks a concrete public-port witness; among logical operations only AND is currently witnessed.
Prerequisites: Already passing public-port witnesses establish combinational settling, a logical operation via AND, and the zero flag for a nonzero result; the ALU has no internal state or reset.
New factor: OR operation selection only
Stimulus: A purely combinational scenario in which the same two 32-bit operand patterns already used by the passing AND witness are present and the OR selector is active.
Support/witness path: No stateful support sequence is needed because the ALU is purely combinational; the existing AND and zero-flag witnesses are support only and are not counted as new evidence.
Public observations: result equals the bitwise OR of the driven a and b and differs from the AND result for the same operands; zero is '0' because the OR result is nonzero.
Forbidden: Do not access internals or hierarchy; do not add clock or reset; do not count support witnesses as new coverage; do not enumerate selectors or operands; do not treat reserved selectors as a legal coverage gap; keep the stimulus scenario-class only with no encodings, hex literals, Python, or test steps.


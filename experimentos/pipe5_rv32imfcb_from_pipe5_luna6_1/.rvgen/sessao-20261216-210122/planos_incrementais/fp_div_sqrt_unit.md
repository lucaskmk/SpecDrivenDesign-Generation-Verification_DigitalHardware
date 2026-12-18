## Publica — incremento 1

Behavior: An accepted request completes within the specified bound, with busy and done following the required non-overlapping, one-cycle completion protocol.
Coverage gap: Request acceptance and completion protocol for a division request
Prerequisites: Reset-established idle outputs are witnessed by the passing reset_outputs_are_zero test.
New factor: Accepted-request completion signaling
Stimulus: A single legal division request using ordinary finite operands and a valid rounding mode.
Support/witness path: Support: start from the reset-established idle state and use the valid division request only to exercise the completion protocol. Do not count the request's arithmetic result as new coverage.
Public observations: busy asserts while the accepted request is in progress.; done stays low until completion, then asserts for one cycle.; busy and done are never simultaneously asserted.; Completion occurs within the specified bound.
Forbidden: Do not claim division arithmetic, rounding, or flags coverage from this case.; Do not add a square-root request, input-mutation check, or busy-request check.

## Publica — incremento 2

Behavior: For a finite, nonzero division with an exactly representable quotient, produce the correctly rounded result with no exception flags.
Coverage gap: Ordinary finite, nonzero division result correctness is not yet witnessed: the passing division case checks timing but never checks the completed result or flags.
Prerequisites: Asynchronous reset establishes the idle state.; Division request acceptance and bounded completion are already witnessed.
New factor: Exact finite division result
Stimulus: Submit a division request using finite, nonzero operands whose quotient is exactly representable in binary32.
Support/witness path: Use the established reset-to-idle and division-request completion sequence as support; do not count request timing as new coverage.
Public observations: On completion, busy is low and done is high.; result matches an independent binary32 reference for the accepted operands.; flags reports no exceptions for this exact operation.
Forbidden: Do not require or inspect internal signals or hierarchy.; Do not use invalid rounding modes or reserved instruction encodings.; Do not claim coverage of rounding modes, special values, input capture, busy-request handling, retention, or reset during an active request.

## Publica — incremento 3

Behavior: With sqrt_mode selecting square root, the completed result and flags are determined by operand_a and the accepted rounding mode; operand_b is ignored.
Coverage gap: Square-root operation selection for a nonnegative finite operand has no completed-result witness.
Prerequisites: Asynchronous reset outputs are witnessed through public ports.; Division request acceptance and completion are witnessed.; An exact finite division result with no exception flags is witnessed.
New factor: Square-root operation selection
Stimulus: Issue a square-root request using a positive finite operand with an exact square root, a valid rounding mode, and an arbitrary operand_b.
Support/witness path: Use the accepted-request and completion handshake to obtain a valid public result. Treat that handshake as support; do not count it as new protocol coverage.
Public observations: At completion, result equals the binary32 square root of the accepted operand_a.; At completion, flags are clear for this exact operation.
Forbidden: Do not require internal signals or hierarchy.; Do not claim coverage of input capture, operand_b independence, square-root rounding modes, or square-root boundary classes.; Do not assert unrelated reset, retention, busy-request, or arithmetic edge-case behavior.

## Publica — incremento 4

Behavior: The division completes with positive infinity and raises DZ.
Coverage gap: Division of a finite nonzero value by positive zero
Prerequisites: A division request is accepted and completes within the specified bound.; Completed result and flags are observable through public outputs.
New factor: Division by zero
Stimulus: Request division of a positive finite binary32 value by positive zero using a valid rounding mode.
Support/witness path: Use the already passing division acceptance and completion scenarios as support; do not count their timing or exact-division behavior as new coverage.
Public observations: The request completes with busy low and done high.; result is positive infinity.; flags reports DZ, with other flags clear.
Forbidden: Do not require internal signals or hierarchy.; Do not claim coverage of negative-zero divisors, other division boundaries, or additional flag classes.


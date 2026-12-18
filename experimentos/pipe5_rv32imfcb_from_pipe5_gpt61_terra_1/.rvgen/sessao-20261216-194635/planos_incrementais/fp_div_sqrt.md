## Publica — incremento 1

Behavior: Reset establishes the specified output state without a clock edge.
Coverage gap: The complete public output state during asynchronous reset lacks a witness.
Prerequisites: The current suite witnesses ready asserted during reset.
New factor: Complete asynchronous reset output state
Stimulus: Reset asserted with the clock held inactive and all other inputs driven to valid values.
Support/witness path: No request or support transaction is needed.
Public observations: Ready is asserted while busy and done are deasserted.; Result and flags are zero.
Forbidden: Accessing internal signals or hierarchy.; Requiring an active request or pending result.; Using reserved operation or rounding-mode encodings.

## Publica — incremento 2

Behavior: A valid request presented while idle enters the busy state.
Coverage gap: Acceptance of a valid request after reset
Prerequisites: The passing suite witnesses all reset outputs with a stationary clock. It does not witness a completed request or post-reset acceptance.
New factor: Valid-request acceptance
Stimulus: A finite normal division request using round-to-nearest-even, presented after reset with consume inactive.
Support/witness path: Use reset to establish idle, then present the valid request as support for observing acceptance.
Public observations: After reset is deasserted, ready indicates idle before acceptance.; After the acceptance edge, busy is high and ready and done are low.
Forbidden: Do not inspect internal state.; Do not require a particular completion latency or arithmetic result in this case.; Do not count reset support as new coverage.

## Publica — incremento 3

Behavior: An accepted division completes within the specified bound and presents its result and per-request flags in the done state.
Coverage gap: Completion of an accepted division request
Prerequisites: Asynchronous reset outputs have a public-port witness.; Acceptance of a valid division after reset and the resulting busy state have a public-port witness.
New factor: Division completion
Stimulus: A positive finite inexact division of one by three using nearest-even rounding, without competing control requests.
Support/witness path: Use reset and the already-witnessed valid-request acceptance as support; do not count them as new coverage.
Public observations: Check the exclusive busy and done states on every clock edge through completion.; Completion occurs no earlier than the next edge and no later than 256 edges after acceptance.; At completion, compare the result and all five flags with an independent exact IEEE 754 oracle.
Forbidden: Access to internal signals or implementation state; Assertions about an exact execution latency; Treating reset or acceptance support as newly covered behavior

## Publica — incremento 4

Behavior: An accepted square-root request produces the correctly rounded square root and its per-request flags.
Coverage gap: Execution and operation selection for FSQRT.S
Prerequisites: The suite witnesses asynchronous reset outputs, valid division acceptance, and bounded division completion with an independent exact-result oracle. It does not yet witness square-root execution.
New factor: FSQRT.S operation selection
Stimulus: A valid RNE square-root request using the same operands as the existing completed division case. The radicand has an exact square root distinct from the previously observed quotient.
Support/witness path: Use reset and request acceptance only as support for observing the square-root result; do not count them as newly covered.
Public observations: Check the public handshake throughout the request and bounded completion. Compare the result bits and all five flags with an independent exact square-root oracle; the result must differ from the existing division result.
Forbidden: Do not inspect internal signals, require a particular iteration count, use host binary32 rounding as the oracle, or add unrelated capture, retention, special-value, or invalid-encoding checks.


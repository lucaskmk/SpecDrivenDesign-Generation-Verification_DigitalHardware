## Publica — incremento 1

Behavior: Reset places the divider in its idle state.
Coverage gap: The complete externally visible idle state during reset has not been witnessed.
Prerequisites: The passing suite witnesses ready asserted during reset.
New factor: Complete idle-state output vector during reset.
Stimulus: Reset asserted in an otherwise quiescent divider scenario.
Support/witness path: None.
Public observations: While reset is asserted, ready is 1, busy is 0, and done is 0.
Forbidden: Do not constrain result while reset is asserted.; Do not inspect internal signals.

## Publica — incremento 2

Behavior: The divider remains idle when reset is released without a request.
Coverage gap: Idle state after reset is deasserted
Prerequisites: The passing suite observes ready, busy and done in the idle state while reset is asserted.
New factor: Reset deassertion
Stimulus: An idle divider with reset released and no request asserted.
Support/witness path: Support: establish the previously witnessed reset idle state before releasing reset.
Public observations: After reset deassertion, ready is 1, busy is 0 and done is 0.
Forbidden: Do not inspect internal signals.; Do not assert a value for result while done is 0.; Do not treat the support reset state as newly covered.

## Publica — incremento 3

Behavior: A supported request presented while ready enters the computing state.
Coverage gap: Acceptance of a supported request while idle
Prerequisites: The public idle-state outputs are witnessed during reset and after reset release.
New factor: A supported start request while idle
Stimulus: An ordinary signed division request with distinct, nonzero operands.
Support/witness path: After observing acceptance, allow the request to complete and consume its result as support for the required completion-bound and state checks. Do not count arithmetic correctness as newly covered.
Public observations: After acceptance, ready is low, busy is high, and done is low.; Completion occurs within the specified bound; check the public state outputs on every observed cycle.; After result consumption, the public state returns to idle.
Forbidden: Inspecting internal signals or implementation hierarchy; Selecting unsupported or malformed instruction encodings; Asserting a result value when done is low; Counting the support transaction as evidence of arithmetic coverage

## Publica — incremento 4

Behavior: A positive, inexact signed division produces the quotient truncated toward zero.
Coverage gap: Correct numerical result for an ordinary signed division request.
Prerequisites: The suite witnesses idle outputs during reset and after reset release.; A supported signed division request is witnessed entering computation, completing within the bound, holding a stable result before consumption, and returning to idle.; The existing test does not compare that result with the required quotient.
New factor: Numerical correctness of the signed quotient.
Stimulus: The same ordinary positive, inexact signed division request used by the existing supported-request case.
Support/witness path: Use reset and the already-witnessed request and completion protocol as support to expose the result. These support behaviors are not newly covered.
Public observations: Observe completion within the specified bound and the required public state throughout the transaction.; When done is asserted, compare result with the signed quotient truncated toward zero.
Forbidden: Do not inspect internal signals or require a particular divider implementation.; Do not treat result stability alone as evidence of numerical correctness.; Do not count support behavior as newly covered.


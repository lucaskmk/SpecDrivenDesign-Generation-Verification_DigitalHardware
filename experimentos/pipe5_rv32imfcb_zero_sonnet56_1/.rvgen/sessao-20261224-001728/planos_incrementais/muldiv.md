## Publica — incremento 1

Behavior: A single accepted MUL request completes through the public handshake and presents the low 32 bits of the product in its done cycle.
Coverage gap: No accepted operation has a witness yet. The only passing test shows that asynchronous reset holds busy and done low. Acceptance of start, completion through done, the result value, the one-cycle done pulse and the return to idle are all untested. Operation decoding, signedness, divide behavior, edge cases, operand capture and abort by reset all depend on this.
Prerequisites: Asynchronous reset forces busy and done low (witnessed by test_reset_forces_idle_outputs).
New factor: Acceptance of one multiply request.
Stimulus: Reset the unit, release reset and leave it idle. Then request one MUL with two small, nonzero, distinct positive operands whose product fits in 32 bits and differs from both operands. Drive the inputs away from the rising edge and hold start for exactly one accepting edge.
Support/witness path: Support only: run the clock and apply reset to reach a known idle state. The witness is the MUL request followed by sampling busy, done and result in each cycle up to the done cycle and in the one cycle after it. The reset support does not count as new coverage.
Public observations: busy and done are both low before the accepting edge, including while start is already asserted.; done appears no later than the second cycle after acceptance.; In every cycle before the done cycle, busy is high and done is low.; In the done cycle, done is high, busy is low and result equals the low 32 bits of the product from an independent integer reference.; In the cycle after the done cycle, busy and done are both low.
Forbidden: Accessing internal signals or any port not declared on muldiv.; Depending on a fixed latency of exactly one or exactly two cycles.; Checking result outside the done cycle.; Adding other opcodes, signed or boundary operands, or divide operations.; Changing operands during the operation, reissuing start, holding start continuously or asserting reset during the operation.

## Publica — incremento 2

Behavior: A MULHU request returns the upper 32 bits of the unsigned 64-bit product in its done cycle.
Coverage gap: Operation decoding of a high-half multiply. The only passing operation witness is MUL returning the low product word, so there is no evidence that op can select bits [63:32] of the product. Divide and remainder operations, signedness, divide special cases, operand capture, start-ignore behavior and mid-operation reset also remain unwitnessed.
Prerequisites: Reset to idle, witnessed by the smoke test. A single multiply accepted and completed through the start/done handshake with a correct result, witnessed by the approved MUL case.
New factor: High-half result selection by op
Stimulus: From idle after reset, issue one MULHU request. Use two operands that both have the most significant bit clear and are large enough that the upper product word is nonzero and differs from the lower product word. This keeps signedness out of the case and makes a low-half result distinguishable.
Support/witness path: Use the same reset, single-request and done-wait path already witnessed by the MUL case. It is support only and does not count as new handshake coverage.
Public observations: done appears within the multiply latency bound. busy is 1 and done is 0 in any cycle before the done cycle. In the done cycle, busy is 0, done is 1 and result equals the upper product word from an independent integer reference model. In the following cycle, busy and done are both 0.
Forbidden: Do not access internal signals. Do not add other opcodes, signed or negative operand interpretation, zero or boundary sweeps, operand changes after acceptance, extra start pulses, back-to-back requests or mid-operation reset. Do not depend on a particular latency within the allowed bound. Do not check result outside the done cycle.

## Publica — incremento 3

Behavior: A single accepted DIVU on ordinary operands (nonzero divisor, inexact division) delivers the unsigned quotient, truncated toward zero, in its one-cycle done pulse within the divide latency bound.
Coverage gap: Unsigned division has no public-port witness, so the whole iterative divide class is untested: its nominal quotient, its done latency of up to 35 cycles and its busy/done handshake. Current witnesses cover only reset-forced idle flags, a nominal MUL with its handshake, and MULHU upper-word selection.
Prerequisites: Reset to idle (witnessed by the smoke test and by the reset support in the approved cases); single-request acceptance and the done-then-idle handshake (witnessed by the MUL case); operation selection by op away from MUL (witnessed by the MULHU case).
New factor: unsigned quotient operation
Stimulus: From idle, issue one DIVU request with both operands having the most significant bit clear, a nonzero divisor smaller than the dividend, and a division that leaves a nonzero remainder. Choose values so that the quotient differs from the remainder, from both operands and from the low product word.
Support/witness path: Support only: apply reset, release it, present start for one accepting edge with operands driven away from the edge, then sample the flags after each following edge until done, failing if the divide latency bound is exceeded.
Public observations: In every cycle before the done cycle, busy is high and done is low. In the done cycle, which occurs no later than cycle 35, busy is low, done is high and result equals the reference unsigned quotient. In the following cycle, busy and done are both low. No fixed latency within the bound is assumed.
Forbidden: No signed division, remainder operations, divide-by-zero or signed overflow operands. No operand or op changes after acceptance, extra start pulses, back-to-back operations or mid-operation reset. No assertions on result outside the done cycle, no internal signal access and no dependence on an exact latency.

## Publica — incremento 4

Behavior: An accepted REMU operation presents the unsigned remainder of the dividend divided by the divisor on result during its done cycle.
Coverage gap: Operation decoding: REMU (unsigned remainder) has no public-port witness. The passing suite covers only MUL, MULHU and DIVU results, so nothing shows that the iterative divider can route its remainder to result.
Prerequisites: Asynchronous reset leaves busy and done low (passing smoke test).; Single-request acceptance, the done pulse and the return to idle are witnessed for a sequential operation (passing MUL case).; Unsigned iterative division completes within the divide latency bound with a correct quotient for an inexact, non-special operand pair (passing DIVU case).
New factor: Selection of the remainder instead of the quotient as the divider result.
Stimulus: From idle, issue one REMU request with the same kind of operands as the passing DIVU case: both operands have the most significant bit clear, the divisor is nonzero and smaller than the dividend, and the division is inexact. Choose them so the remainder differs from the quotient, the dividend, the divisor and the low product word. Keep the operands and operation selector stable for the whole operation.
Support/witness path: Support only: apply reset to reach a known idle state, then use the already witnessed single-request handshake. Wait for done within the divide latency bound and read result in the done cycle. This support is not counted as new coverage.
Public observations: Before the done cycle, busy is high and done is low.; done appears within the divide latency bound.; In the done cycle, busy is low, done is high and result equals the unsigned remainder from an independent integer reference model.; In the following cycle, busy and done are both low.
Forbidden: Signed DIV or REM, or any operand with the most significant bit set.; Divide-by-zero or signed-overflow operands.; Changing op, a or b after acceptance, or pulsing start during busy or the done cycle.; Asserting reset during the operation or during the done cycle.; Back-to-back or continuous-start sequences.; Operand sweeps, randomized operands or a second focal operation.; Requiring a specific latency within the allowed bound.; Accessing internal signals.


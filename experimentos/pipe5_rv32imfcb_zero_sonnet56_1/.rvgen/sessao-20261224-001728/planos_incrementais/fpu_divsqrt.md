## Publica — incremento 1

Behavior: A single FDIV.S of finite normal operands with an exact quotient is accepted from idle and completes with the correct numeric result, using the specified busy and done handshake.
Coverage gap: No accepted operation has a witness yet. There is no evidence that a valid FDIV.S request is accepted, runs as a multicycle busy phase, and completes with a numeric result in the fp_round format (strategy rows 7 and 13, nominal exact-division class). The only existing test covers reset holding busy and done low.
Prerequisites: Asynchronous reset drives busy and done low, which the current passing suite already witnesses.
New factor: Numeric division completion
Stimulus: Release reset, leave the unit idle, then request one division of two identical positive normal operands, so the quotient is exact and needs no sign, exponent-difference or sticky handling. Withdraw the request after acceptance and keep the operands stable.
Support/witness path: Support only: apply reset and release it to reach a known idle state, then wait for done with the strategy's bounded timeout. No other operation is needed, and reset is not counted as newly covered.
Public observations: busy and done are both low when the request is first presented. After acceptance, busy is high and done is low until completion, and the latency is within the non-special bounds. In the completion cycle done is high and busy is low, and all six result outputs match the reference model, including special low and zero special_result and special_flags. In the following cycle both busy and done are low.
Forbidden: Do not use internal signals or require an exact latency. Do not check result outputs outside the completion cycle. Do not add square root, special operands, inexact quotients, sign or exponent variation, operand changes during busy, held start, back-to-back requests or mid-operation reset.

## Publica — incremento 2

Behavior: A request carrying the square-root opcode is accepted and completes with the square root of operand a in numeric form.
Coverage gap: FSQRT.S opcode selection and its numeric result (strategy rows 1 and 7) have no witness. The only completed operation in the suite is an exact division.
Prerequisites: Already witnessed: asynchronous reset clearing the handshake, acceptance from idle, the busy-to-done-to-idle sequence, and an exact numeric result with all six result outputs checked.
New factor: Square-root operation selection
Stimulus: After a support reset, present a single square-root request from idle. Operand a is a positive normal perfect square with an exact root. Operand b is a distinct normal value, chosen so that dividing a by b would give a visibly different exponent and mantissa. Hold the inputs stable and wait for completion within the contract timeout.
Support/witness path: Support only: the clock and reset release, followed by the already-witnessed idle request and done wait. These are not counted as new coverage.
Public observations: In the completion cycle, sign, exp, mant, special, special_result and special_flags all match the exact-arithmetic reference for the square root of a. The done latency falls within the non-special bounds, busy is low while done is high, and the unit returns to idle on the next cycle.
Forbidden: Do not inspect internal signals. Do not assert an exact latency. Do not add inexact roots, special operands, variation of b, opcode rejection, back-to-back requests or mid-operation input changes. Do not check result outputs outside the completion cycle.

## Publica — incremento 3

Behavior: FDIV.S of an inexact quotient reports mant(0) as sticky and packs the truncated quotient bits above it.
Coverage gap: Numeric FDIV.S with an inexact quotient (strategy row 7): no current witness shows the remainder-based sticky bit set, or the fraction, guard and round bits of a non-terminating quotient. Both passing completions are exact results.
Prerequisites: FDIV.S request accepted from idle, with busy/done completion handshake (passing exact-quotient case); Numeric result form with all six outputs checked in the completion cycle (passing FDIV.S and FSQRT.S cases)
New factor: inexact quotient
Stimulus: A single FDIV.S from idle using two positive normal operands. The dividend significand is larger than the divisor significand, so the quotient needs no normalization shift relative to the passing exact case. The quotient has a non-terminating binary expansion with an asymmetric bit pattern, so shifted or swapped mantissa bits are visible. The expected outputs come from the exact rational reference model.
Support/witness path: Support only: apply asynchronous reset, start the single clock, release reset away from the rising edge, present the request while idle, then wait for done with the 80-cycle timeout.
Public observations: In the completion cycle, mant matches the reference in all 27 bits, with mant(0) = 1; In the same cycle, sign and exp match the reference; In the same cycle, special = 0, special_result is zero and special_flags is zero; done is reached within the numeric latency bound
Forbidden: Internal signals or hierarchy access; Floating-point arithmetic in the reference model; Special operands, subnormals, negative operands or FSQRT.S; Operand swapping, changing inputs after acceptance, back-to-back requests or mid-operation reset; Asserting an exact latency value; Checking result outputs outside the completion cycle

## Publica — incremento 4

Behavior: FDIV.S of a finite nonzero dividend by a zero divisor completes in the special form, delivering a correctly signed infinity with only the DZ flag.
Coverage gap: The special result form (special = 1) has no witness. All three approved completions are numeric, so no test shows the special_result and special_flags path, including the DZ flag for a finite nonzero dividend over zero.
Prerequisites: Asynchronous reset leaves the handshake idle (smoke test).; An FDIV.S request is accepted from idle and completes with a single done cycle (exact quotient case).; All six result outputs are observable in the completion cycle (approved numeric cases).
New factor: Zero divisor selecting the divide-by-zero special result
Stimulus: From idle after reset release, issue one FDIV.S request with a positive normal dividend and a positive zero divisor. Keep the inputs stable until completion.
Support/witness path: Support only: reset, clock start, then one start request. Wait for done with the 80-cycle timeout and sample in the completion cycle. The reset and handshake steps are not counted as new coverage.
Public observations: done is 1 and busy is 0 in the completion cycle, reached within the special-result latency bound of 1 to 80 cycles. The numeric lower bound does not apply.; special is 1.; special_result is positive infinity.; special_flags has DZ set, with NV, OF, UF and NX clear.; sign is 0, exp is 0 and mant is all zeros.
Forbidden: Internal signals or hierarchy access.; Requiring an exact latency, or applying the numeric minimum latency to this special result.; Varying operand signs, the operation code, or other special operand classes in the same case.; Checking result outputs outside the completion cycle.; Repeating the already witnessed numeric quotient or square-root relations.


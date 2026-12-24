## Publica — incremento 1

Behavior: A single accepted operation keeps busy high for the specified fixed interval, then raises done for exactly one cycle, then returns to idle.
Coverage gap: Test strategy section 7: no witness yet that an accepted operation follows the fixed busy/done timing table. The current suite only shows that reset forces the component idle.
Prerequisites: Asynchronous reset drives busy and done low (already witnessed by test_reset_forces_idle).
New factor: Fixed-latency start/busy/done handshake of one accepted operation
Stimulus: After reset is released, request one FADD of two ordinary positive normal operands whose sum is exact and finite nonzero, using round-to-nearest-even. Request it with a single-cycle start pulse and hold the other inputs unchanged for the whole operation. Observe the handshake on every cycle from before acceptance until the component is idle again.
Support/witness path: Support: apply and release reset to reach a known idle state. While done is high, read special, special_flags, sign, exp and mant to confirm that the completion belongs to the requested addition. This result check is only a witness and does not count as coverage of operation routing, rounding bits or special values.
Public observations: busy and done are both low before acceptance. busy is high and done is low for five clock cycles after the accepting edge. busy is low and done is high for exactly one cycle. Both are low afterwards. During the done cycle, special is low, special_flags shows no flags, and sign, exp and mant match the exact sum in the fp_round input format.
Forbidden: Do not vary fp_op, rm or operands during the operation. Do not re-pulse or hold start. Do not assert reset mid-operation. Do not use special operands, subnormals or inexact sums. Do not check result outputs while done is low. Do not access internal signals.

## Publica — incremento 2

Behavior: FSUB negates the effective sign of operand b, so the result is a minus b.
Coverage gap: Operation selection for FSUB: no passing witness shows that the second term is effectively negated, or that a finite result can be negative. The only result checked so far is a positive FADD.
Prerequisites: Asynchronous reset leaves the component idle (witnessed by the smoke test).; A single start pulse is accepted and done follows the fixed latency (witnessed by the approved handshake case).; A finite nonzero FADD result is reported correctly through special, special_flags, sign, exp and mant (witnessed by the approved handshake case).
New factor: Effective negation of the second term selected by the FSUB operation code
Stimulus: One FSUB operation on two positive, finite, normal operands, with the subtrahend larger in magnitude than the minuend so the exact difference is nonzero and negative. Both operands are exactly representable and no guard, round or sticky bits are involved. Keep the same operand class and rounding mode as the passing FADD case, and use a single start pulse from idle.
Support/witness path: Support only: apply reset, release it, confirm idle, pulse start once, then wait for done using the already witnessed handshake. Read the result during the done cycle. Timing is not newly covered here.
Public observations: During the done cycle, special is deasserted and special_flags reports no flags.; During the done cycle, sign indicates a negative result.; During the done cycle, exp and mant match the normalized magnitude of the exact difference, as derived from the integer oracle definition.
Forbidden: Do not use internal signals or hierarchy access.; Do not check result outputs while done is deasserted.; Do not add other operation codes, rounding modes, special values, zero results or subnormals.; Do not change inputs after acceptance to probe input capture.; Do not add further handshake or reset-abort assertions as focal checks.; Do not use host floating-point arithmetic to derive expected values.

## Publica — incremento 3

Behavior: FMUL reports the product of the first two operands, a times b, as a normalized finite nonzero result in the fp_round input format.
Coverage gap: Operation selection for FMUL (strategy section 1): no passing case has observed a product result. FADD and FSUB are the only operations witnessed.
Prerequisites: Already witnessed: reset to idle, start/busy/done acceptance with fixed latency, and normalized finite result outputs with special and flags clear (FADD and FSUB cases).
New factor: Multiplication of the two operands as the selected operation.
Stimulus: From idle, run one FMUL on two finite, normal, nonzero operands of ordinary magnitude. Their exact product must be distinguishable from their sum and their difference. Keep the rounding mode as in the passing cases and leave the ignored third operand at a neutral value.
Support/witness path: Support only: apply reset, release it, issue a single start pulse, and wait a bounded time for done. These steps are not newly covered behavior.
Public observations: In the done cycle, special is deasserted, special_flags is clear, and sign, exp and mant match the exact integer model of the product. Do not check special_result.
Forbidden: Do not vary rm. Do not use NaN, infinity, zero or subnormal operands. Do not test ignored-operand independence, input capture, FMA variants or rejected fp_op values. Do not repeat the cycle-by-cycle handshake checks. Do not access internal signals. Do not use host floating-point arithmetic as the oracle.

## Publica — incremento 4

Behavior: An addition with one infinite operand and one finite nonzero operand reports the infinity, keeping that operand's sign, through the special-result outputs during the done cycle.
Coverage gap: Special-result class, infinity: no witness yet shows that an infinite operand is reported with special asserted, a signed infinity in special_result and no flags. Every accepted operation so far was finite and nonzero with special deasserted.
Prerequisites: Passing witness for reset release to idle; Passing witness for single-pulse start acceptance and the fixed busy/done handshake; Passing witness for FADD operation selection with finite operands
New factor: Infinite operand classification
Stimulus: After reset and a confirmed idle state, request one FADD with a single start pulse. One operand is a negative infinity, the other is a finite nonzero normal value, and the rounding mode is the same nearest-even mode used by earlier cases.
Support/witness path: Support only: reset, release, single start pulse, and a bounded wait for done, all already witnessed by the passing suite and not counted as new coverage.
Public observations: During the done cycle, special is asserted; During the done cycle, special_result is the infinity carrying the infinite operand's sign; During the done cycle, special_flags reports no exception
Forbidden: Asserting sign, exp or mant, which are unspecified when special is asserted; NaN operands, zero operands, two infinities or invalid-operation combinations; Changing the operation away from FADD or varying the rounding mode; Changing inputs after acceptance, or testing reset abort or ignored start; Accessing internal signals


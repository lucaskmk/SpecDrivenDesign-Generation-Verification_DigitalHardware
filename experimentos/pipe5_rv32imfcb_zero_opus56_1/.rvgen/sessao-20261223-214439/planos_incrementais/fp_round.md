## Publica — incremento 1

Behavior: For an exact normal value, changing only the sign input from positive to negative sets the result sign bit and leaves the packed exponent and fraction fields unchanged.
Coverage gap: Field routing and packing, sign claim: no passing test shows that the sign input determines the sign bit of the result. The current suite only witnesses the packing of a positive, exact, normal value.
Prerequisites: Exact normal packing of exponent and fraction for a positive value, witnessed by test_fp_round_smoke
New factor: Negative sign input
Stimulus: Apply the same exact normal value class as the passing baseline, with an asymmetric fraction, an in-range normal exponent, a zero discarded remainder and round-to-nearest-even, but with the sign input negative. Exponent, significand and rounding mode stay identical to the baseline.
Support/witness path: None required: the behavior is directly observable on the result port after combinational settling, and the existing positive baseline provides the comparison point.
Public observations: The full result word equals the baseline packed value with only the sign bit set; The exponent and fraction fields of result are identical to those of the positive baseline
Forbidden: Accessing internal signals or hierarchy; Using any port not declared by fp_round, including a clock or reset; Changing the exponent, significand or rounding mode relative to the baseline; Using a nonzero discarded remainder, or a subnormal, overflow or zero input; Presenting a nonzero significand whose leading bit is clear; Sweeping exponents, fraction bits or rounding modes; Claiming coverage of rounding, flag generation or sign-dependent rounding direction

## Publica — incremento 2

Behavior: For a fixed inexact normal value, rm alone determines whether the retained significand is kept or incremented by one unit in the last place.
Coverage gap: Test strategy section 2, rounding mode selection: no passing test applies a nonzero discarded remainder or any mode other than RNE, so the dependence of the rounding increment on rm has no public-port witness.
Prerequisites: Exact positive normal value packed correctly into the exponent and fraction fields (witnessed by test_fp_round_smoke); Sign routed to result[31] without disturbing the other fields (witnessed by test_fp_round_negative_sign_exact_normal)
New factor: Rounding mode selection of the increment decision
Stimulus: Hold one positive, mid-range normal value whose retained significand is even and whose discarded bits form an exact tie. Keep sign, exp and sig constant and change only rm across the five defined modes: RNE, RTZ, RDN, RUP and RMM. The retained fraction must not be all ones, so an increment stays within the fraction field and causes no rounding carry into the exponent.
Support/witness path: None required: the block is purely combinational, so the increment decision is directly observable on result and flags after settling for each rm value.
Public observations: result equals the unincremented packed value for RNE, RTZ and RDN; result equals the packed value one unit in the last place higher for RUP and RMM; result sign and exponent fields stay the same in all five modes; flags report only NX in all five modes
Forbidden: Accessing internal signals or any undeclared port; Assuming a clock, reset or handshake; Changing sign, exp or sig between the compared modes; Reserved rm encodings; Nonzero sig without its leading one set; Rounding carry, subnormal, overflow or zero-input scenarios; Exhaustive sweeps of the discarded bits or operands; Host floating-point rounding as the reference model

## Publica — incremento 3

Behavior: When a nonzero significand has a biased exponent beyond the largest finite exponent, the packed value is replaced by the overflow result. In round-to-nearest-even with positive sign this is positive infinity with a zero fraction, and OF and NX are asserted even though the guard, round and sticky bits are all zero.
Coverage gap: Test strategy section 6 (Overflow selection): no passing test drives a nonzero significand with an exponent above the finite binary32 range, so replacement of the packed value and the OF flag have no public-port witness.
Prerequisites: Exact normal packing of sign, exponent and fraction is witnessed by test_fp_round_smoke.; The sign bit is shown to be independent of the exponent and fraction fields by test_fp_round_negative_sign_exact_normal.; Observation of the flags port, including NX for an inexact finite result, is witnessed by test_fp_round_mode_selects_increment_on_even_tie.
New factor: Exponent above the finite range
Stimulus: Use a positive value with a nonzero asymmetric fraction, zero guard, round and sticky bits, and round-to-nearest-even mode. First present it with an in-range normal exponent as the reference. Then change only the exponent to the first value above the finite range, keeping sign, significand and rounding mode fixed.
Support/witness path: Support only: the in-range exact normal reference with the same sign, significand and rounding mode shows that the exponent alone causes the change. It is already covered and is not counted as new evidence.
Public observations: For the in-range reference, result is the exactly packed finite value and flags are all zero.; After only the exponent changes, all bits of result equal positive infinity, with no input fraction bits leaking into the fraction field.; After only the exponent changes, flags show OF and NX asserted, with NV, DZ and UF deasserted.
Forbidden: Do not access internal signals or hierarchy.; Do not vary the rounding mode or sign, or sweep the overflow replacement table.; Do not reach overflow through a rounding carry from the largest finite exponent.; Do not use nonzero guard, round or sticky bits.; Do not include subnormal, underflow or zero-significand scenarios.; Do not present a nonzero significand whose leading bit is zero.; Do not sweep multiple out-of-range exponents.

## Publica — incremento 4

Behavior: When the significand is zero, the output is a zero with the given sign and no flags, even when the exponent is above the finite range and would cause overflow for a nonzero significand.
Coverage gap: Zero priority (Test strategy section 7): no passing test drives a zero significand, so there is no evidence that zero input overrides exponent-based overflow. This is the least complex missing behavior because it changes one input and needs no additional transformation. Rounding carry, subnormal alignment with sticky preservation, underflow detection, and sign-dependent rounding and overflow selection also have no witness and will remain uncovered once the budget is used.
Prerequisites: Exact normal packing of sign, exponent and fraction is witnessed by test_fp_round_smoke.; Sign routing to the result sign bit is witnessed by test_fp_round_negative_sign_exact_normal.; Overflow to positive infinity with OF and NX for a nonzero significand at the first exponent above the finite range is witnessed by test_fp_round_exponent_above_finite_range_overflows.
New factor: Zero significand overriding exponent-based overflow
Stimulus: Hold a positive sign, round-to-nearest-even mode and the first exponent above the finite range. Start with a legal nonzero significand that has its leading one set, then change only the significand to zero.
Support/witness path: Support only: the nonzero significand at the same sign, exponent and mode produces positive infinity with OF and NX, establishing that overflow is active before the significand becomes zero. This repeats already covered behavior and does not count as new coverage.
Public observations: Support: with the nonzero significand, result is positive infinity and flags show only OF and NX.; Focal: after only the significand changes to zero, all bits of result equal positive zero.; Focal: after the same change, all five bits of flags are zero.
Forbidden: Accessing internal signals, hierarchy or implementation details.; Presenting a nonzero significand whose leading bit is zero.; Changing sign, exponent or rounding mode between the support and focal observations.; Using reserved rounding mode encodings.; Sweeping exponents, modes or signs exhaustively.; Counting the overflow support observation as new coverage.; Adding assertions about subnormal, underflow or rounding carry behavior.; Assuming a clock, reset or any undeclared port.


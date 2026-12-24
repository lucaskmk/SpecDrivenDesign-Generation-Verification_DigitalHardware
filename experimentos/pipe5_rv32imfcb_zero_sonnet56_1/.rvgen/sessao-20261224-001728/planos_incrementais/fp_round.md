## Publica — incremento 1

Behavior: On the numeric path, the sign input sets the sign bit of the packed result and leaves the exponent field, fraction field and flags unchanged for an exact value.
Coverage gap: Field placement, sign: there is no witness with a negative sign on the numeric path. The only passing test drives a positive exact value, so routing of the sign input to the top result bit is unproven.
Prerequisites: Exact normal value packs correctly with no flags on the numeric path, as witnessed by smoke_fp_round_packs_one
New factor: negative input sign
Stimulus: Reuse the exact normal value, rounding mode and numeric-path selection already witnessed, with the bypass inputs held at their distinctive background values. Change only the sign to negative.
Support/witness path: No support sequence is needed. The component is combinational and the focal behavior is directly visible on the result and flags ports. The existing positive-sign smoke test is the comparison baseline.
Public observations: result differs from the positive-sign baseline only in its top bit; flags remain all clear; no value from the bypass inputs appears on either output
Forbidden: changing the exponent, significand or rounding mode from the witnessed baseline; selecting the bypass path; using an inexact, subnormal or overflowing value; accessing internal signals; using a clock or reset

## Publica — incremento 2

Behavior: Asserting the special selector makes result and flags equal the special result and special flags inputs, in place of the numerically packed value.
Coverage gap: Test strategy group 1, bypass selection and routing. No current test asserts the special control class, so nothing shows that the special result and special flags reach the public outputs.
Prerequisites: Numeric-path packing of an exact normal value with no flags, already witnessed by the smoke test. This provides a known baseline that differs from the bypass values in both result and flags.
New factor: bypass selection
Stimulus: Start from the already-passing exact positive normal numeric input, with distinctive non-default values held on the special result and special flags inputs. Change only the special selector from numeric to bypass, keeping every other input unchanged.
Support/witness path: The numeric-path observation of the same exact input is support only. It shows that the outputs differ from the special inputs before the selector changes, and it adds no new coverage.
Public observations: With the selector in bypass, result equals special_result and flags equal special_flags, bit for bit. The support observation shows the numerically packed result with no flags.
Forbidden: Do not change sign, exp, mant, rm, special_result or special_flags between the two observations. Do not walk bits, test the bypass path's independence from numeric inputs, or add rounding, overflow or subnormal cases. Do not access internals, use a clock or reset, or violate the normalized-mantissa precondition.

## Publica — incremento 3

Behavior: On the numeric path, an exactly representable normal value with a nonzero fraction has its fraction bits placed, without offset, reversal or truncation, into the result fraction field, and raises no flags.
Coverage gap: Field placement, fraction (Test strategy group 2). Every passing numeric-path witness uses a zero fraction, so nothing shows that the significand fraction bits reach the result fraction field at the correct position and in the correct order.
Prerequisites: Exact numeric-path packing of a normal value with zero fraction, witnessed by the smoke test.; Selection of the numeric path over the bypass inputs, witnessed by the bypass selection case.
New factor: nonzero significand fraction
Stimulus: Use a positive, exactly representable normal value at the same exponent and rounding mode as the passing baseline, with the numeric path selected and the bypass inputs held at distinctive background values. Change only the fraction of the significand, keeping the integer bit set and the guard, round and sticky bits clear. Use a small representative set that isolates a single fraction bit at the lowest, an interior and the highest fraction position.
Support/witness path: No support sequence is needed. The component is combinational, and the fraction placement is directly observable on result and flags after the inputs settle.
Public observations: result keeps the sign and exponent fields of the exact baseline.; The result fraction field has only the bit corresponding to the driven significand fraction bit.; flags show no exception.
Forbidden: Nonzero guard, round or sticky bits.; Varying the sign, exponent, rounding mode or bypass selector.; Exhaustive sweep of all fraction positions.; Access to internal signals or any clock or reset.

## Publica — incremento 4

Behavior: On the numeric path, an exact normal value places its biased exponent in the result exponent field.
Coverage gap: Exponent field placement (Test strategy group 2). Every approved numeric-path witness uses the same biased exponent, so nothing shows that result bits 30..23 follow the exp input for normal values. Rounding, carry, overflow, subnormal shift and sticky, saturation, tininess and history independence also lack witnesses, but they are more complex and will remain unwitnessed within this budget.
Prerequisites: Already passing: exact numeric-path packing with no flags (smoke), sign placement, numeric-path selection against a distinctive bypass background, and fraction placement.
New factor: biased exponent value
Stimulus: Hold a positive, exact, normalized significand with an empty fraction, round-to-nearest-even, the numeric path selected and the distinctive bypass background. Change only the exponent across the normal range: the smallest normal exponent, the largest normal exponent, and interior values with asymmetric bit patterns that expose a truncated, shifted or reordered exponent field.
Support/witness path: No support sequence is needed. The component is combinational, and the behavior is directly observable on result and flags after a short settle time.
Public observations: For each exponent, result has a clear sign bit, an exponent field equal to the driven biased exponent and a zero fraction, and flags are all clear.
Forbidden: Do not vary sign, significand, rounding mode, special or the bypass background. Do not include exponents at or below zero, or at or above the overflow threshold. Do not add rounding, carry, overflow or subnormal checks. Do not access internals or use clock or reset.


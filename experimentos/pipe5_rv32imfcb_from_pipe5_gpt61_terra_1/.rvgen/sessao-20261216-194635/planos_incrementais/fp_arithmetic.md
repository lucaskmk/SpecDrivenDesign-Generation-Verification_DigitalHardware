## Publica — incremento 1

Behavior: Changing operand1 changes the sum by the corresponding amount when the other inputs are fixed.
Coverage gap: FADD.S sensitivity to operand1
Prerequisites: The passing smoke test witnesses an exact positive finite FADD.S result under RNE with zero flags.
New factor: Operand1 sensitivity
Stimulus: An exact positive finite FADD.S scenario under RNE with operand2 and operand3 fixed and operand1 distinct from its smoke-test value.
Support/witness path: Use the existing smoke case as the baseline; it supplies no new coverage.
Public observations: Compare result and flags with an independent exact-arithmetic binary32 oracle.; Verify that the difference from the baseline result equals the change in operand1 and that flags remain zero.
Forbidden: Do not inspect internal signals or require persistent state.; Do not count the support case as newly covered.; Do not use host floating-point results as the sole oracle.

## Publica — incremento 2

Behavior: Changing operand2 changes the exact sum by the same amount when all other inputs remain fixed.
Coverage gap: Independent FADD sensitivity to operand2.
Prerequisites: The existing suite witnesses exact positive finite FADD under RNE.; The existing suite witnesses operand1 sensitivity.
New factor: Operand2 sensitivity
Stimulus: Use FADD under RNE with positive finite operands and exact normal results. Hold operand1 and operand3 fixed while varying operand2.
Support/witness path: The baseline addition is support for comparison with the changed-operand2 addition; it is not newly covered behavior.
Public observations: Compare result and flags for both inputs against an exact-rational binary32 oracle.; Require the result difference to equal the operand2 difference.
Forbidden: Inspecting internal signals or relying on state.; Changing another input while testing operand2 sensitivity.; Claiming coverage of other selectors, rounding modes, or special values.

## Publica — incremento 3

Behavior: Changing only operand3 must not affect the FADD.S result or flags.
Coverage gap: FADD.S output independence from changes to the unused third operand.
Prerequisites: Passing public-port witnesses cover an exact positive finite FADD.S result and sensitivity to each of its two used operands. They do not isolate a change to operand3.
New factor: Independence from operand3
Stimulus: FADD.S under RNE with fixed positive finite operands yielding an exact normal sum, and two distinct finite values for operand3.
Support/witness path: Use the first operand3 value as the baseline and the second as the public witness; keep every other input fixed. The baseline is support, not new coverage.
Public observations: Both results equal the exact sum from an independent rational oracle.; Both flags outputs are zero and remain unchanged.
Forbidden: Internal signals or hierarchical access; Changing another input alongside operand3; Treating special-value operand3 behavior as covered by this finite-value case; Claiming the remaining strategy is complete

## Publica — incremento 4

Behavior: FADD returns positive infinity without flags when one used operand is positive infinity and the other is finite.
Coverage gap: Non-invalid infinity result for addition with a used infinity operand.
Prerequisites: Exact finite FADD under RNE has a passing public-port witness.; Sensitivity to each used FADD operand has a passing public-port witness.
New factor: Positive infinity in a used FADD operand.
Stimulus: Select FADD under RNE with positive infinity as the first operand, a positive finite second operand, and a finite unused third operand.
Support/witness path: None; the focal behavior is directly observable at the outputs.
Public observations: The settled result is positive infinity.; The settled flags are all clear.
Forbidden: Accessing implementation internals.; Treating this case as evidence for other special-value classes or operations.; Using host floating-point results as the sole oracle.


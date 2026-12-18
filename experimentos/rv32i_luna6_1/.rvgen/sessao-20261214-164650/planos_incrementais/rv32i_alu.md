## Publica — incremento 1

Behavior: SUB result behavior
Coverage gap: The passing suite witnesses only the ADD result for one operand pair. SUB result behavior has no public-port witness; the other selectors, edge cases, and comparison flags also lack evidence.
Prerequisites: The existing ADD case witnesses that operand inputs and the result output are connected and that the combinational result path responds.
New factor: SUB computes operand_a minus operand_b modulo 2^32.
Stimulus: Select SUB with distinct, asymmetric operands and observe the subtraction result.
Support/witness path: None; the result is directly observable on the public result port.
Public observations: Assert that result equals operand_a minus operand_b modulo 2^32.
Forbidden: Do not require or inspect implementation internals.; Do not use malformed or illegal instruction encodings as stimulus.; Do not count ADD behavior or comparison-flag behavior as newly covered.

## Publica — incremento 2

Behavior: The equal output reflects whether the two 32-bit operands are exactly equal, independently of the selected operation.
Coverage gap: Exact equality flag behavior: no current case observes the equal output.
Prerequisites: none
New factor: Exact operand equality
Stimulus: With the already exercised ADD selector held fixed, use a nonzero asymmetric operand pair that is equal, then a pair differing in exactly one bit.
Support/witness path: 
Public observations: The equal output is asserted for the equal pair.; The equal output is deasserted for the one-bit-different pair.
Forbidden: Do not inspect implementation internals.; Do not require assertions about the other comparison flags or the ALU result for this focal behavior.; Do not require exhaustive operand enumeration.

## Publica — incremento 3

Behavior: ADD returns the low 32 bits when the mathematical sum exceeds the 32-bit unsigned range.
Coverage gap: ADD modulo-2^32 wraparound at the unsigned boundary
Prerequisites: Basic ADD result behavior already has a public-port witness.
New factor: ADD wraparound
Stimulus: Apply ADD to an operand at the maximum 32-bit unsigned value and an operand of one; the result wraps to zero.
Support/witness path: No support sequence is required; the result is directly observable through the public result port.
Public observations: Check that result is zero for the wraparound sum.
Forbidden: Do not require internal signals or hierarchy.; Do not count the case as new evidence for comparison flags, selector independence, or other operations.; Do not add unrelated assertions about flags or other arithmetic cases.

## Publica — incremento 4

Behavior: SUB produces the modulo-2^32 result when the subtrahend exceeds the minuend.
Coverage gap: SUB underflow wraparound
Prerequisites: SUB result behavior already has a passing public-port witness.
New factor: SUB underflow wraps modulo 2^32.
Stimulus: Select SUB with a zero minuend and a one-unit subtrahend.
Support/witness path: 
Public observations: Check that result is the 32-bit all-ones value.
Forbidden: Do not require internal signals or hierarchy.; Do not add another ordinary, non-underflow SUB case.


## Publica — incremento 1

Behavior: SUB produces the 32-bit modular difference of its operands.
Coverage gap: SUB result operation has no public-port witness.
Prerequisites: none
New factor: SUB operation selection
Stimulus: Select subtraction with distinct operands whose difference is distinguishable from their sum.
Support/witness path: 
Public observations: The public result output equals the operands' 32-bit modular difference.
Forbidden: Do not require internal signals or hierarchy access.; Do not count this case as evidence for subtraction wraparound or other operations.

## Publica — incremento 2

Behavior: ADD retains only the low 32 bits when the mathematical sum exceeds the 32-bit unsigned range.
Coverage gap: ADD wraparound at the 32-bit boundary
Prerequisites: A passing public-port witness for nominal ADD
New factor: ADD modular wraparound
Stimulus: Apply the ADD selector to operands whose sum crosses the 32-bit boundary.
Support/witness path: None; the focal behavior is directly observable through the combinational result port.
Public observations: Assert that result equals the low 32 bits of the sum.
Forbidden: Do not require or inspect implementation internals.; Do not assert unrelated comparison-flag behavior.; Do not add another operation or edge case to this scenario.

## Publica — incremento 3

Behavior: SUB wraps modulo 2^32 when the subtraction borrows across bit 31.
Coverage gap: SUB underflow wrapping: subtracting a larger unsigned operand from a smaller one must retain the low 32 result bits.
Prerequisites: Ordinary SUB result is witnessed by the existing passing case.
New factor: SUB underflow wrapping
Stimulus: Select SUB with a smaller unsigned minuend and a larger unsigned subtrahend, exercising a borrow across bit 31.
Support/witness path: 
Public observations: Assert that result is the expected modulo-2^32 difference.
Forbidden: Do not require internal signals or hierarchy.; Do not assert comparison flags as part of this focal behavior.; Do not add unrelated operations or comparison cases.

## Publica — incremento 4

Behavior: The AND selector produces the bitwise conjunction of the current operands.
Coverage gap: AND result operation
Prerequisites: None; the declared combinational inputs and result output suffice.
New factor: Bitwise AND result
Stimulus: Apply operands with both shared set bits and nonshared set bits, and select AND.
Support/witness path: 
Public observations: Observe through the declared result port that the output contains exactly the bits set in both operands.
Forbidden: Do not require internal signals or hierarchy.; Do not assert unrelated comparison-flag behavior.


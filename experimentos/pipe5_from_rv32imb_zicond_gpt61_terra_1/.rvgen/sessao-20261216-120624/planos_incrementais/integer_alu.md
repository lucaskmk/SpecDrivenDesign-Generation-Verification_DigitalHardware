## Publica — incremento 1

Behavior: ADD discards carry beyond the 32-bit result.
Coverage gap: Modular wraparound in addition
Prerequisites: The passing suite witnesses a legal ADD with a non-overflowing sum through the public result port.
New factor: Addition wraparound
Stimulus: A legal ADD with the instruction and first operand unchanged from the passing case, and a second operand that makes the unsigned sum exceed the 32-bit range with a nonzero reduced result.
Support/witness path: None required.
Public observations: After combinational settling, result equals the independently calculated sum reduced modulo 2³².
Forbidden: Do not require internal signals, illegal encodings, a clock, or pipeline integration. Do not add another operation or edge case.

## Publica — incremento 2

Behavior: SUB returns the difference of its two supplied operands.
Coverage gap: Basic subtraction through a legal OP instruction
Prerequisites: The passing nominal ADD case witnesses addition of distinct public operands.; The approved ADD case witnesses modular addition wraparound.; Other operation classes and subtraction are not witnessed by those cases.
New factor: Subtraction
Stimulus: A legal SUB instruction with the same distinct positive operands used by the passing nominal ADD case.
Support/witness path: None; the subtraction result is directly observable.
Public observations: After combinational settling, result equals the first operand minus the second.
Forbidden: Do not access internal signals or require a clock or reset.; Do not use illegal or malformed instruction encodings.; Do not count pipeline integration or implementation structure as observable through this interface.

## Publica — incremento 3

Behavior: A legal AND instruction returns the bitwise conjunction of the supplied operands.
Coverage gap: Bitwise AND with asymmetric register operands.
Prerequisites: The passing suite witnesses ordinary ADD, ADD wraparound, and SUB through the public result port.; These witnesses do not establish bitwise logic behavior.
New factor: Bitwise AND
Stimulus: A legal register-register AND instruction with asymmetric operands containing both shared set bits and bits set in only one operand. Choose patterns that distinguish the conjunction from either operand and from addition and subtraction.
Support/witness path: None; the focal behavior is directly observable.
Public observations: After combinational settling, result equals the independently calculated bitwise conjunction.
Forbidden: Do not require internal signals, a clock, or a reset.; Do not use illegal or malformed instruction encodings.; Do not count other logical operations or pipeline integration as covered.

## Publica — incremento 4

Behavior: OR produces the bitwise inclusive OR of the supplied operands.
Coverage gap: Register-form inclusive OR has no public-port witness.
Prerequisites: The passing suite witnesses two-operand OP execution with ADD, SUB and AND, including an ADD wraparound case and asymmetric AND operands.
New factor: Inclusive OR
Stimulus: A legal register-form OR instruction with asymmetric operands containing shared set bits, bits set exclusively in each operand, and bits clear in both operands.
Support/witness path: None required; the result is directly observable.
Public observations: After combinational settling, result equals the independent bitwise inclusive-OR oracle.
Forbidden: Do not inspect internals, use illegal encodings, or infer coverage of other operations from this case.


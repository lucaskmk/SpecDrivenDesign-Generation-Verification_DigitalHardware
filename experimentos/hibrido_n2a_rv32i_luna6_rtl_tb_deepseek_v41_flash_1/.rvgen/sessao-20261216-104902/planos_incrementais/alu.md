## Publica — incremento 1

Behavior: An ADD whose mathematical sum exceeds the 32-bit range returns the low 32 bits.
Coverage gap: ADD modulo-2^32 wraparound
Prerequisites: ADD result behavior has a passing public-port witness.
New factor: ADD overflow wraparound
Stimulus: ADD operands whose sum carries out of the 32-bit result range.
Support/witness path: None; the existing ADD result witness establishes the operation and public result path.
Public observations: Assert the result equals the sum modulo 2^32.
Forbidden: Do not require internal signals.; Do not assert unrelated flags for this focal behavior.

## Publica — incremento 2

Behavior: The equality flag is high for identical operands and low when exactly one operand bit differs.
Coverage gap: Equality flag: no public-port assertion establishes that it distinguishes identical from one-bit-different operands.
Prerequisites: Known binary inputs and combinational propagation are already witnessed by the ADD result tests.
New factor: Equality flag behavior.
Stimulus: With one selected operation held fixed, drive an identical nonzero operand pair and then a pair differing in exactly one bit.
Support/witness path: None; the equality flag is directly observable on the public interface.
Public observations: equal is high for the identical pair.; equal is low for the one-bit-different pair.
Forbidden: Do not require or inspect implementation internals.; Do not claim operation-independence of the equality flag from this case.; Do not assert unrelated result or comparison-flag behavior.

## Publica — incremento 3

Behavior: For the XOR operation, result is the bitwise XOR of the current operands.
Coverage gap: XOR result behavior
Prerequisites: none
New factor: XOR result semantics
Stimulus: Select XOR and provide a mixed-bit operand pair whose bitwise XOR is distinguishable from the corresponding AND and OR results.
Support/witness path: None; drive the declared ALU inputs directly.
Public observations: After combinational propagation, result equals the bitwise XOR of operand_a and operand_b.
Forbidden: Do not inspect hierarchy or require internal signals.; Do not use an instruction encoding as stimulus; this is a direct ALU-port case.; Do not count flags or other operation behavior as newly covered.

## Publica — incremento 4

Behavior: SUB returns operand_a minus operand_b modulo 2^32.
Coverage gap: SUB result for a non-wrapping subtraction
Prerequisites: A public-port operand-to-result check is already witnessed by ADD and XOR cases.; Nominal arithmetic behavior is already witnessed by the ADD case.
New factor: SUB result transformation
Stimulus: Select SUB with distinct positive operands whose difference is nonnegative and does not wrap.
Support/witness path: None; the focal result is directly observable through the declared inputs and result output.
Public observations: The result equals operand_a minus operand_b.
Forbidden: Do not require or inspect implementation internals.; Do not treat flags as newly covered by this case.; Do not use reserved, illegal, unallocated, or malformed operation encodings.


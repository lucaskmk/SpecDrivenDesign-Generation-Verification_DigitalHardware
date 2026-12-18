## Publica — incremento 1

Behavior: equal is '1' exactly when operand_a and operand_b have identical bit patterns.
Coverage gap: Equality output for equal operands: no public-port assertion establishes that equal is '1'.
Prerequisites: none
New factor: Equal operands
Stimulus: Use the defined ADD operation with identical nonzero operands. Check all four outputs after combinational propagation.
Support/witness path: 
Public observations: equal is '1'.; less_signed and less_unsigned are '0'.; result is the exact ADD result.
Forbidden: Do not inspect hierarchy or require implementation internals.; Do not apply a clock or reset.; Do not use reserved, illegal, unallocated, or malformed instruction encodings.

## Publica — incremento 2

Behavior: equal is 0 when operand_a and operand_b differ as 32-bit bit patterns.
Coverage gap: The equal output being 0 for unequal operands has no public-port assertion.
Prerequisites: The passing suite establishes the equal-operands case with equal = 1 and uses a defined operation with known binary inputs.
New factor: Unequal operands
Stimulus: Apply the defined ADD operation to two unequal operands.
Support/witness path: None; the focal behavior is directly observable through the equal output.
Public observations: After combinational propagation, equal is 0.
Forbidden: Do not require internal signals or hierarchy.; Do not require a clock or reset.; Do not treat unasserted arithmetic or ordering outputs as newly covered.

## Publica — incremento 3

Behavior: less_signed is 1 when operand_a is less than operand_b under signed interpretation.
Coverage gap: A true less_signed comparison for distinct operands.
Prerequisites: None; the declared binary inputs and public less_signed output suffice.
New factor: Signed less-than is true for distinct operands.
Stimulus: Select the defined ADD operation and use two distinct positive operands with operand_a less than operand_b.
Support/witness path: None; direct public-port stimulus suffices.
Public observations: After combinational propagation, observe less_signed = 1.
Forbidden: Do not inspect internals or count the ADD result and prior equality assertions as new coverage.

## Publica — incremento 4

Behavior: Selecting SUB produces operand_a minus operand_b modulo 2^32.
Coverage gap: SUB result behavior has no public-port witness.
Prerequisites: The suite already witnesses a result derived from the declared operands under ADD.; The suite drives the operation input and observes the result output through public ports.
New factor: SUB selection
Stimulus: Select SUB with distinct operands whose subtraction has a nonzero result.
Support/witness path: 
Public observations: The public result equals the operands' difference modulo 2^32.
Forbidden: Do not inspect or require implementation internals.; Do not claim coverage of subtraction wraparound, other operations, or comparison behavior.; Do not add exhaustive operand enumeration.


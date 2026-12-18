## Publica — incremento 1

Behavior: When operation selects bitwise AND, the result port presents the bitwise conjunction of operand_a and operand_b.
Coverage gap: Bitwise logic (AND operation) has no public-port witness; the passing suite exercises only the add operation and observes only the result port for addition.
Prerequisites: Operation decoding and presentation of a selected result on the result port are witnessed by the passing add test; bitwise AND reuses this decode-and-present path with a different operation code.
New factor: Bitwise AND
Stimulus: A pair of operands driven with the AND operation code; the expected result is the bitwise conjunction of the two operands.
Support/witness path: The component is purely combinational; drive operand_a, operand_b, and operation, then observe result after propagation. No multi-step support sequence is required because the focal behavior is directly observable on the result port.
Public observations: result equals the bitwise AND of operand_a and operand_b.
Forbidden: Do not assert internal signals or implementation details. Do not assert the comparison outputs as part of this focal behavior. Do not require specific operand literals beyond the scenario class. Do not count the input-driving support as newly covered behavior.

## Publica — incremento 2

Behavior: The equal output is '1' exactly when operand_a equals operand_b and '0' otherwise, computed independently of the operation code.
Coverage gap: The equality comparison output (equal) belongs to the declared 'Equality and comparison outputs' semantic class and has no public-port witness; the current suite observes only result for add and AND, leaving equal, less_signed, and less_unsigned entirely unobserved.
Prerequisites: Operand driving and public output observation are already witnessed by the add and AND tests. The equal port is a declared public output of the entity and requires no prior internal witness.
New factor: equality comparison
Stimulus: Drive two equal operands with a fixed operation code and observe the equality comparison output after combinational propagation.
Support/witness path: None required; the behavior is directly observable through the equal public port without any support sequence.
Public observations: The equal output reads '1' when the two driven operands are equal.
Forbidden: Do not inspect internal ALU signals; do not require exhaustive enumeration of all operation codes for this focal behavior; do not shift the focal behavior to less_signed or less_unsigned in this case.

## Publica — incremento 3

Behavior: less_signed is '1' exactly when operand_a is less than operand_b interpreted as 32-bit two's-complement signed integers, independent of the operation code; witnessed as '1' for a signed-less operand pair and as '0' for a pair whose signed order is not less.
Coverage gap: The less_signed comparison output (signed two's-complement less-than) has no public-port witness. Among the comparison outputs only equal has been witnessed (true and false); less_unsigned and the signed/unsigned order relations are still uncovered, while add and AND only witness the result path.
Prerequisites: Driving operand_a, operand_b and operation and observing a comparison output after combinational propagation already have passing witnesses: test_equal_output witnesses the comparison-output channel on these same ports, and test_add witnesses operand driving plus output observation. No retained state, reset, clock, or internal hierarchy is required because rv32_alu is purely combinational.
New factor: signed less-than comparison on the less_signed output (two's-complement order rather than identity)
Stimulus: Hold a single fixed operation code across both drives, since the comparison outputs are declared independent of operation and that code is not the focal behavior. Drive operand_a and operand_b to two operand pairs: one pair for which operand_a is signed-less than operand_b (operand_a carries the sign bit set against a small positive operand_b), and one pair for which the signed order is not less even though the unsigned order would be, so that a correct signed interpretation must report '0'. Describe the scenario class only; no encodings, literals, or step sequences are specified here.
Support/witness path: Support only: assert the three declared input ports (operand_a, operand_b, operation) and allow combinational propagation, reusing the drive/observe path already witnessed by test_equal_output. Focal witness transaction: read the less_signed output for each of the two operand pairs. Assert nothing else as newly covered.
Public observations: less_signed is '1' for the signed-less operand pair and '0' for the pair whose signed order is not less (while its unsigned order would be less), establishing the 'exactly when' contract of the signed less-than interpretation on less_signed. No claim is made about result, equal, or less_unsigned from this case.
Forbidden: Do not count less_unsigned, the signed/unsigned compare-result packing operations, shift amount slicing, arithmetic-versus-logical shift distinction, or operation-independence across all operation codes as covered by this case. Do not assert result, equal, or less_unsigned as part of the focal witness. Do not require any internal signal, selector, or hierarchy. Do not select reserved, illegal, or unallocated operation encodings. Do not place instruction encodings, hex literals, Python, clock edges, or test-step sequences in the stimulus.

## Publica — incremento 4

Behavior: For operation codes outside the allocated set 0000-1001, the result output is zero.
Coverage gap: Unsupported operation codes (1010 through 1111) have no public-port witness; the normative contract requires the result output to be zero for these codes while comparison outputs retain their operand-defined meanings.
Prerequisites: Operation input is driven and result output is observable; allocated operation codes (add, AND) already have passing witnesses demonstrating operation decoding and result selection.
New factor: Unsupported operation code handling
Stimulus: Drive an unsupported operation code with arbitrary operand values and observe that the result output is zero.
Support/witness path: None required; the focal behavior is directly observable through the result port without any support sequence.
Public observations: result is zero for an unsupported operation code.
Forbidden: Do not assert internal implementation details; do not require exhaustive enumeration of every unsupported code; do not use reserved, illegal, or malformed instruction encodings as stimulus; do not count comparison-output re-evaluation as newly covered since those outputs already have passing witnesses.


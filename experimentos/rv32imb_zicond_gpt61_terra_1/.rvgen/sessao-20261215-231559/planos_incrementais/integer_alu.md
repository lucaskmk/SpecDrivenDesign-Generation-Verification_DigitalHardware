## Publica — incremento 1

Behavior: A legal SUB instruction returns the first supplied operand minus the second, reduced to 32 bits.
Coverage gap: Register subtraction has no public-port witness.
Prerequisites: The passing suite witnesses register ADD with distinct nonzero operands through the public ports.
New factor: Register subtraction
Stimulus: A legal SUB instruction using the same supplied operand values as the existing ADD case.
Support/witness path: The existing ADD case supplies the comparison witness; no additional support sequence is needed.
Public observations: After combinational settling, result equals the first operand minus the second.
Forbidden: Do not inspect internals, use illegal encodings, or add unrelated edge cases.

## Publica — incremento 2

Behavior: A change to rs1_data updates the result while the instruction and rs2_data remain fixed.
Coverage gap: Combinational response to an independent change of rs1_data
Prerequisites: The passing suite witnesses nominal register ADD and SUB through the public result port.; The nominal ADD witness supplies a known baseline for this case.
New factor: Independent rs1_data change
Stimulus: A legal register ADD with a fixed second operand and two distinct first operands producing distinguishable sums.
Support/witness path: Use the existing nominal ADD scenario as the baseline; its role is support, not new coverage.
Public observations: The baseline result matches the independently calculated sum.; After rs1_data changes and the combinational logic settles, result matches the new independently calculated sum.
Forbidden: Accessing implementation internals; Changing instr or rs2_data between the two observations; Using an illegal or malformed instruction

## Publica — incremento 3

Behavior: ADD returns the low 32 bits of an overflowing sum.
Coverage gap: Modular addition when the unsigned sum exceeds the 32-bit range.
Prerequisites: The smoke test witnesses ordinary register ADD through the public ports.; The approved subtraction case witnesses register SUB decoding and execution.; The approved ADD case witnesses combinational response to an rs1_data change.
New factor: Unsigned addition wraparound
Stimulus: A legal register ADD with nonzero operands whose sum exceeds the 32-bit range and has a nonzero wrapped result.
Support/witness path: No support sequence is needed; result directly exposes the focal behavior.
Public observations: After combinational settling, result equals the independently calculated sum reduced modulo the 32-bit range.
Forbidden: Do not use internal signals, a clock, or reset.; Do not use illegal or malformed instruction encodings.; Do not count unrelated behaviors as newly covered.

## Publica — incremento 4

Behavior: Changing the second operand of ADD changes the result according to modular addition.
Coverage gap: Combinational response to an independent change of rs2_data.
Prerequisites: The suite witnesses nominal ADD and SUB results.; The suite witnesses ADD responding to an rs1_data change.; The suite witnesses ADD wraparound.
New factor: Independent rs2_data responsiveness
Stimulus: A legal register ADD with a fixed instruction and first operand, and distinct second-operand values that produce distinct sums.
Support/witness path: Use the initial ADD result as the baseline; it supports the responsiveness witness and is not counted as new coverage.
Public observations: After each input change settles, result equals the independently computed modular sum.; The result changes when only rs2_data changes.
Forbidden: Internal signals or hierarchy; Clock or reset assumptions; Illegal or malformed instruction encodings; Unrelated operation coverage or exhaustive enumeration


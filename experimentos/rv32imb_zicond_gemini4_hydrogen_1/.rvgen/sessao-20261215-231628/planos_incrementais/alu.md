## Publica — incremento 1

Behavior: ADD produces the low 32 bits of the unsigned sum of operands a and b, discarding any carry-out beyond bit 31 without saturation.
Coverage gap: 32-bit modular wrap-around edge case for ADD
Prerequisites: Nominal combinational ADD without 32-bit carry-out (witnessed by test_alu_add_smoke)
New factor: Thirty-two-bit modular wrap-around on ADD carry-out
Stimulus: Drive operand a to the maximum unsigned thirty-two-bit value and operand b to a small positive integer greater than one with alu_op selecting addition so the sum crosses the thirty-two-bit boundary to a distinct non-zero wrapped remainder.
Support/witness path: Direct combinational observation of the result output port after driving a, b, and alu_op; no prior support sequence is required.
Public observations: The result output port equals the thirty-two-bit modular sum with carry beyond bit thirty-one discarded, distinct from a, b, zero, and the maximum thirty-two-bit value.
Forbidden: Do not access internal signals of the alu entity.; Do not reference clock or reset ports since alu is purely combinational.; Do not switch alu_op away from addition in this incremental case.; Do not include hex literals, binary encodings, or test steps.

## Publica — incremento 2

Behavior: Purely combinational SUB operation selected via alu_op outputs the 32-bit difference of operand a minus operand b.
Coverage gap: Modular subtraction operation (SUB) decoding and computation in Test strategy section 2
Prerequisites: Combinational ADD operation decoding on alu_op; Direct 32-bit operand routing from inputs a and b to output result
New factor: Subtraction operation selection via alu_op
Stimulus: Drive distinct non-zero 32-bit operands onto inputs a and b with unsigned a greater than unsigned b and select the SUB operation on alu_op, choosing operands whose difference is distinct from a, b, and their sum.
Support/witness path: Direct combinational propagation from inputs a, b, and alu_op to output result.
Public observations: Output result equals the 32-bit difference a minus b after combinational settling; Output result differs from the ADD sum and from operand b for the driven inputs
Forbidden: Do not access internal signals or hierarchical paths inside the DUT; Do not reference clock or reset signals on this combinational entity; Do not combine unrelated ALU operation families or wrap-around edge cases into this single focal case

## Publica — incremento 3

Behavior: When alu_op selects SUB and unsigned(a) is strictly less than unsigned(b), result produces the low 32 bits of (unsigned(a) - unsigned(b)) modulo 2^32, discarding the borrow.
Coverage gap: 32-bit modular borrow wrap-around for SUB when unsigned(a) < unsigned(b)
Prerequisites: test_alu_add_smoke; test_alu_add_wraparound; test_alu_sub
New factor: 32-bit unsigned borrow wrap-around on subtraction
Stimulus: Select the subtraction operation on alu_op with an unsigned primary operand a strictly smaller than secondary operand b, using non-degenerate operands whose modular difference wraps below zero and remains distinct from a, b, and their modular sum.
Support/witness path: Direct combinational observation through public ports by driving a, b, and alu_op for SUB and sampling result after combinational settling.
Public observations: result equals the 32-bit modular difference (a - b) modulo 2^32 with borrow discarded; result differs from operand a, operand b, and the 32-bit modular sum (a + b) modulo 2^32
Forbidden: Accessing internal DUT signals or hierarchy; Driving undeclared ports such as clk or rst; Testing multiple alu_op encodings in the same case; Using degenerate operands where subtraction wrap-around matches addition or operand b

## Publica — incremento 4

Behavior: When alu_op selects the bitwise AND operation, result outputs the bit-by-bit logical conjunction of inputs a and b across all thirty-two bit positions.
Coverage gap: Bitwise logic operation class (bitwise AND selection and evaluation across all four input bit-pair combinations)
Prerequisites: Combinational propagation from public inputs (a, b, alu_op) to public output result; Basic alu_op decoding witnessed by ADD and SUB
New factor: Bitwise AND operation selection
Stimulus: Drive the ALU with the bitwise AND operation selector and a pair of non-degenerate thirty-two-bit operands containing all four combinations of bit values across separate lanes so that the bitwise conjunction output is distinct from both operands and from arithmetic or alternative logic operations.
Support/witness path: Direct combinational observation of result while driving a, b, and alu_op through the declared public ports.
Public observations: Output port result equals the bitwise logical conjunction of inputs a and b at every bit position; Output port result is distinguishable from input a, input b, modular addition, modular subtraction, bitwise OR, and bitwise XOR on the same operand pair
Forbidden: Do not sweep multiple alu_op encodings in the same test case; Do not use degenerate operands such as zero or equal inputs that collapse distinct operations; Do not reference clock, reset, or internal hierarchy signals; Do not include binary encodings, hex literals, or Cocotb test steps


## Publica — incremento 1

Behavior: ADD returns only the low 32 bits of the sum of operands a and b, discarding carry-out beyond bit 31 without overflow traps or saturation.
Coverage gap: 32-bit modular addition wrap-around edge case (Test strategy section 2: Modular Addition, Subtraction, and Shifted-Add)
Prerequisites: Combinational ADD operation selection and non-wrapping addition verified by test_alu_add_smoke
New factor: 32-bit addition carry wrap-around
Stimulus: Keep the ADD operation selected and apply distinguishable non-zero operands whose 32-bit unsigned sum overflows past the most significant bit so the wrapped low 32-bit remainder differs from both operands and zero-extension.
Support/witness path: Direct combinational observation on the public ports a, b, alu_op, and result after combinational propagation.
Public observations: result equals the low 32 bits of the wrapped modular sum of a and b
Forbidden: Do not inspect internal signals or hierarchy; Do not introduce another alu_op encoding in this case; Do not use clock edges on the purely combinational alu entity

## Publica — incremento 2

Behavior: Combinational 32-bit modular subtraction producing the low 32 bits of the primary operand minus the secondary operand, including borrow wrap-around when the primary operand is smaller than the secondary operand
Coverage gap: Modular subtraction (SUB) in the arithmetic class
Prerequisites: Basic combinational addition operation witness; 32-bit modular addition wrap-around witness
New factor: Subtraction operation selection
Stimulus: Drive distinct non-zero 32-bit operands onto the primary and secondary inputs with the subtraction operation selected, choosing values where the difference is distinguishable from addition and operand pass-through and where the primary operand is smaller than the secondary operand to exercise 32-bit modular borrow wrap-around
Support/witness path: Direct combinational propagation from the declared input ports to the declared output port without support sequences
Public observations: The output port equals the 32-bit modular difference of the primary operand minus the secondary operand
Forbidden: Do not access internal DUT signals or hierarchy; Do not drive or wait on clock or reset ports; Do not combine shifted-add, comparison, or bitwise operations into this case

## Publica — incremento 3

Behavior: When the operation selector chooses bitwise conjunction, every bit of the result equals the logical conjunction of the corresponding bits of the primary and secondary operands without cross-bit carry or coupling.
Coverage gap: Bitwise logic operations: bitwise conjunction (AND) across all four input bit-pair combinations
Prerequisites: Combinational propagation from primary operand, secondary operand, and operation selector inputs to the result output port (witnessed by existing ADD and SUB tests).
New factor: Bitwise conjunction operation selection (AND)
Stimulus: Scenario class driving the bitwise conjunction operation selector with a single pair of asymmetric 32-bit operands whose aligned bit lanes simultaneously cover all four two-bit input combinations (both bits clear, primary bit set only, secondary bit set only, both bits set).
Support/witness path: Direct combinational observation of the result output port from the declared public input ports.
Public observations: The result output port matches the bit-by-bit conjunction of the two input operands and is distinguishable from either input operand alone as well as from modular addition or subtraction outputs.
Forbidden: Do not sweep multiple operation selector encodings in this case, do not combine other bitwise or arithmetic operations, do not reference internal signals, and do not assume clock or reset ports.

## Publica — incremento 4

Behavior: Combinational bitwise OR evaluation across all bit positions where each output bit of result is asserted whenever either or both corresponding bits of primary operand a and secondary operand b are asserted.
Coverage gap: Bitwise logic operation OR across all four two-bit input combinations
Prerequisites: Combinational propagation from public inputs a, b, and alu_op to public output result; Bitwise AND operation across all four two-bit input combinations
New factor: Bitwise OR operation selection via alu_op
Stimulus: Drive alu_op to select the bitwise OR operation while applying asymmetric operands a and b whose corresponding bit pairs cover all four combinations of zero and one in separate byte lanes, ensuring the operands differ from one another and produce an output distinct from each input and from previously covered arithmetic and logic operations.
Support/witness path: Direct combinational observation on public output port result following settling of public input ports a, b, and alu_op; no prior support sequence is needed.
Public observations: Public port result equals the bitwise OR of inputs a and b across all thirty-two bits; Public port result is distinguishable from operand a, operand b, bitwise AND, modular addition, and modular subtraction for the applied inputs
Forbidden: Clock or reset stimulus on this combinational interface; Inspection of internal signals or architecture hierarchy; Combining additional operations or edge cases into the same test case; Degenerate all-zero or identical operands that fail to distinguish OR from PASS_B, AND, or ADD


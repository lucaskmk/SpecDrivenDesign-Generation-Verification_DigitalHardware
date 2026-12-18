## Publica — incremento 1

Behavior: With a and b held at the smoke-test operands (small positive values, a greater than b), selecting the SUB code makes `result` equal (a - b) mod 2^32. This differs from the ADD result already witnessed for the same operands.
Coverage gap: Selector decode (strategy section 1) and arithmetic (section 2): the only witness is ADD on the smoke operands. No public-port evidence shows that changing only `alu_op` selects a different function of (a, b), and SUB has no witness at all.
Prerequisites: ADD smoke witness with a=5, b=3 passes: inputs are driven, settle, and `result` is sampled correctly on the public ports; The ADD result for these operands is already known, so the new result can be shown to differ from it
New factor: alu_op selects SUB instead of ADD
Stimulus: Reuse the smoke operand pair unchanged: the same a and b as the passing ADD test, a larger than b, both small and positive. Drive the SUB selector code and let the inputs settle. Then sample `result`. Compare it with an independent reference computed in the test as the 32-bit-masked difference a - b. Also assert that the expected SUB value differs from the expected ADD value for this pair.
Support/witness path: None needed. `result` is directly observable on the public port after the settle delay. The existing ADD smoke case is only the baseline for the 'differs from ADD' check and is not counted as newly covered.
Public observations: `result` after settling, with a, b and the SUB `alu_op` code driven on the declared ports; The observed `result` equals the reference (a - b) mod 2^32; The observed `result` differs from the ADD expectation for the same a and b; On mismatch, the assertion message reports alu_op, a, b, expected and observed in hex
Forbidden: Changing a or b relative to the smoke vector, which would add a second factor; Operand-swapped (borrow or wrap) SUB, equal-operand SUB, or other SUB edge cases, which belong to later cases; Sweeping other alu_op codes, comparisons, shifts, bitwise operations, PASS_B or reserved codes in this case; Reading internal signals or the hierarchy; Sampling `result` at the same instant the inputs change; Driving 'U' or 'X' values; Binary literals; use hex for std_logic_vector values

## Publica — incremento 2

Behavior: With alu_op selecting XOR, each result bit is the exclusive-or of the corresponding bits of a and b. This is a per-bit function with no carry, borrow or cross-bit dependence. The result differs from what OR, AND, ADD and SUB would give for the same operands.
Coverage gap: Bitwise logic (XOR, OR, AND, section 4) has no public-port witness. The suite only shows that alu_op selects ADD and SUB. No per-bit Boolean function of a and b has been observed.
Prerequisites: Smoke test: the ADD selector routes a + b to result (passing).; Approved case 1: changing only alu_op to SUB changes result away from the ADD value (passing). This shows alu_op selects among functions of the same a and b.
New factor: alu_op selects the bitwise XOR function
Stimulus: Scenario class: a single combinational check. Choose one operand pair whose bit patterns partly overlap and partly differ, with both operands having many 1 bits and 0 bits in different positions. The test setup must compute reference values with independent Python integer operations and assert that the XOR, OR, AND, ADD and SUB expectations are pairwise distinct. Hold a and b fixed, select the XOR operation, let the inputs settle, then compare result with the XOR reference.
Support/witness path: None needed. The focal behavior is directly observable on result, and no prior state or support sequence is involved.
Public observations: result equals the XOR reference computed in the test, reported in hex.; result differs from the OR, AND, ADD and SUB reference values for the same a and b.; Only the ports a, b, alu_op and result are used. The test has no clk or rst.
Forbidden: Do not use operands for which XOR, OR or AND coincide, such as a equal to b, a or b equal to zero, or a or b equal to all ones.; Do not repeat a plain arithmetic selection (ADD/SUB) with new literals.; Do not add OR, AND, shifts, comparisons, PASS_B or reserved codes in this case.; Do not add walking-one sweeps, random regression or order-reversal sweeps in this case.; Do not reference CPU-level instructions, instruction fields or internal signals.; Do not sample result at the instant the inputs change.

## Publica — incremento 3

Behavior: With a and b held fixed, selecting the OR code makes result the per-bit inclusive-or of a and b. Result bit i is a[i] OR b[i], which differs from the XOR, AND, ADD and SUB results for the same operands.
Coverage gap: Bitwise OR (alu_op 1000) has no public-port witness. The current suite witnesses only ADD, SUB and XOR. Of the remaining unwitnessed behaviors (OR, AND, SLT/SLTU, shifts, PASS_B, reserved codes), OR is the simplest. It is a stateless per-bit function with no signed interpretation, no shift-amount slicing and no ignored operand.
Prerequisites: The smoke test shows that inputs can be driven and result sampled after settling. The SUB case shows that changing only alu_op changes the selected function. The XOR case shows that a per-bit bitwise function is observable with the operand pair 0xF0F0F0F0 / 0xFF00FF00. All three pass.
New factor: alu_op selects the OR function
Stimulus: Scenario class: a single combinational check of the OR selector. Drive operand a with the pattern of alternating high-nibble ones (0xF0F0F0F0) and operand b with the pattern of alternating byte halves (0xFF00FF00), the same operand pair the XOR witness used. Set alu_op to the private OR code (1000). Let the inputs settle, then sample result. In the setup, compute independent references for OR, XOR, AND, ADD and SUB from these operands. Assert that the five references are pairwise distinct before driving the DUT.
Support/witness path: None needed. result is directly observable on the public port, so no support sequence is used.
Public observations: After settling, result equals the independently computed OR reference, 0xFFF0FFF0. Result differs from the XOR (0x0FF00FF0), AND (0xF000F000), ADD and SUB references for the same operands. On mismatch, report alu_op, a, b, expected and observed in hex.
Forbidden: Do not use a different operand pair that makes OR equal to another operation's result. Do not sweep operands or opcodes. Do not combine OR with AND or other selectors in the same case. Do not test the reserved codes, shifts, comparisons or PASS_B here. Do not sample at the same instant as the input change. Do not use binary literals, X or U inputs, or internal signals. Do not count XOR, SUB or ADD as newly covered.

## Publica — incremento 4

Behavior: With a and b held fixed, alu_op = AND makes result the per-bit logical AND of a and b. The result differs from the XOR, OR, ADD and SUB results for the same operands.
Coverage gap: Selector decode and bitwise semantics of AND (alu_op 1001) have no public-port witness. The suite has witnesses for ADD, SUB, XOR and OR only. Test strategy section 4 (Bitwise) is therefore missing its third opcode.
Prerequisites: Combinational settle-then-sample observation of result (passing in the smoke test and in all approved cases); alu_op selection of a function of a and b (ADD and SUB witnessed); Per-bit bitwise operand routing with the section 4 operand pair (XOR and OR witnessed)
New factor: alu_op selects AND
Stimulus: Reuse exactly the section 4 bitwise operand pair already used by the XOR and OR cases (the alternating-nibble pattern in a and the alternating-byte pattern in b), unchanged. Drive only alu_op to the AND code, let the inputs settle, then sample result. In the setup, compute the independent reference values for AND, XOR, OR, ADD and SUB from the operands and assert that they are pairwise distinct.
Support/witness path: None needed. result is directly observable on the public port after the inputs settle.
Public observations: result equals the reference per-bit AND of a and b, as given in section 4 for this operand pair; result differs from the reference XOR, OR, ADD and SUB values for the same operands; Failure message reports alu_op, a, b, expected and observed in hex
Forbidden: Changing a or b relative to the XOR and OR cases (only alu_op may vary); Sweeping walking-one patterns, a = b cases or randomized vectors; Combining AND with other opcodes, shifts, comparisons, PASS_B or reserved codes in this case; Re-testing XOR or OR as a focal behavior; Using internals, hierarchy, a clock or a reset (the alu has none); Sampling result at the same instant as the input change; Driving non-0/1 values


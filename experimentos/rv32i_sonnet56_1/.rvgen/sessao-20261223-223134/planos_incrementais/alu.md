## Publica — incremento 1

Behavior: With the operands held constant, changing only alu_op from the ADD code to the SUB code changes result from the sum to the difference a minus b.
Coverage gap: Operation selection (strategy class 1): only the ADD selector has a public witness. No test shows that changing alu_op selects a different operation, and SUB has no nominal evidence.
Prerequisites: The passing smoke_add test already shows that both operands reach result, that the ADD selector works, and that result can be sampled combinationally after simulation time advances.
New factor: Subtraction selected by alu_op
Stimulus: Use one pair of distinct nonzero operands, with the first larger than the second so that no borrow or signed overflow occurs. Observe the pair with ADD selected, then change only the selector to SUB.
Support/witness path: Drive a, b and alu_op, then read result. The ADD observation is support that uses already-witnessed behavior and establishes that the later change comes from the selector alone.
Public observations: The full 32-bit result equals the sum under ADD and the ordered difference a minus b under SUB. Each failure message reports alu_op, a, b, the expected value and the observed value.
Forbidden: Do not include borrow, wraparound or signed-overflow cases. Do not include other selector codes, including shifts, comparisons, bitwise operations and undefined codes. Do not use a clock, reset or internal signals. Do not change the operands between the two observations.

## Publica — incremento 2

Behavior: ADD returns only the low 32 bits of the mathematical sum when that sum exceeds the unsigned 32-bit range.
Coverage gap: Arithmetic wrap modulo 2^32 has no witness. The existing ADD cases produce sums that fit in the word, and the existing SUB case needs no borrow. Also still unwitnessed are the shift, comparison, bitwise and undefined-selector classes.
Prerequisites: Nominal ADD with a non-wrapping sum is witnessed by the passing smoke test.
New factor: Discarding the carry out of the most significant bit in ADD
Stimulus: With the ADD selector, drive one operand at the unsigned maximum and the other as the smallest non-zero value, so the mathematical sum is exactly one past the 32-bit range.
Support/witness path: No support sequence is needed. The operands and selector are driven directly, simulation time advances for combinational settling, and the full result is observed.
Public observations: All 32 bits of result equal the low word of the mathematical sum, which is zero.; The failure message reports alu_op, a, b, the expected value and the observed value.
Forbidden: Do not access internal signals or hierarchy.; Do not use a clock or reset.; Do not add SUB borrow, signed overflow or carry-sweep cases to this case.; Do not include shift, comparison, bitwise or undefined-selector checks.

## Publica — incremento 3

Behavior: An undefined alu_op code forces result to zero even when the operands give a nonzero result under a defined operation.
Coverage gap: Operation selection, undefined selector class: no existing witness shows that an alu_op code not listed as an operation produces an all-zero result. The defined-code evidence so far covers only ADD (nominal and wrap) and SUB.
Prerequisites: ADD drives a nonzero result from known operands (smoke_add).; Changing only alu_op with constant operands updates result combinationally (alu_op_change_selects_subtraction).
New factor: Selection of an undefined alu_op code
Stimulus: Hold two nonzero operands constant and first select a defined operation that gives a nonzero result. Then change only the selector to one representative code from the undefined class.
Support/witness path: Use the already witnessed ADD as support to establish a nonzero result with the same operands. This shows that the later zero comes from the selector change. ADD is not counted as new coverage.
Public observations: result is nonzero and equals the ADD value while the defined code is selected (support).; After only alu_op changes to the undefined code, all 32 bits of result are zero.
Forbidden: Access to internal signals or hierarchy; Clock or reset; Changing a or b between the support observation and the focal observation; Enumerating all undefined codes; Adding checks for bitwise, shift or comparison operations; Using zero-valued operands that could give a zero result regardless of the selector

## Publica — incremento 4

Behavior: XOR returns the position-by-position exclusive OR of a and b, with no carry or borrow between bit positions.
Coverage gap: Test strategy section 6, bitwise routing: no passing test selects XOR, OR or AND, so no public-port witness shows that a result bit depends only on the operand bits at the same position. This case targets XOR only.
Prerequisites: Already witnessed by passing tests: driving a, b and alu_op and observing the full result after simulation time advances, and selecting a defined operation through alu_op. No shift, comparison or prior-state behavior is needed.
New factor: Position-independent exclusive-OR combination of the operands.
Stimulus: A single XOR transaction with fixed operands whose bit positions include all four input pairings (both clear, only a set, only b set, both set), spread across the whole word including the most significant region. Choose the operands so that the expected XOR result differs from what ADD, SUB, OR, AND or passing either operand through would produce.
Support/witness path: No support sequence is needed. The focal behavior is directly observable on result from the single driven transaction.
Public observations: After driving a, b and alu_op and letting simulation time advance, compare all bits of result with the exclusive OR of the two operands. The failure message reports alu_op, a, b, the expected value and the observed value.
Forbidden: No internal signals or hierarchy access. No clock or reset. No OR or AND assertions, one-hot bit sweeps, shift, comparison, randomized or undefined-code checks. No repetition of the ADD, SUB, wraparound or undefined-selector relations already covered.


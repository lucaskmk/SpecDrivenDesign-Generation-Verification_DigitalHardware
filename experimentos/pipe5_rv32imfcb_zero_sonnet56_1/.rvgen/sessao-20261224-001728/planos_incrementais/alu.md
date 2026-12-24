## Publica — incremento 1

Behavior: With both operands held constant, each defined selector code routes the result of its own operation to the result port.
Coverage gap: Test strategy section 1, selector decoding: only ADD (code 0) has a public-port witness. No other defined selector code (1 to 36) has been shown to select its own operation.
Prerequisites: The passing smoke_add witness shows that driving op, a and b and then allowing combinational settling gives an observable result.
New factor: selector value
Stimulus: Hold the operands at the first fixed selector-decoding pair from the Test strategy, the same pair used by smoke_add. Step through every defined non-ADD selector code and compare each settled result with that code's entry in the normative selector table.
Support/witness path: No support sequence is needed. The entity is combinational, so each selector value is witnessed directly on result after settling.
Public observations: All 32 bits of result for each applied selector code, with a failure message naming the code, the expected value and the observed value.
Forbidden: Do not access internals. Do not use clock or reset. Do not vary a or b. Do not include reserved selector codes, the second bit-operation operand pair, shift-amount sweeps, random operands or other edge cases.

## Publica — incremento 2

Behavior: An unassigned ALU selector value drives all 32 bits of `result` to zero, even when both operands are nonzero.
Coverage gap: Test strategy section 1, reserved selector class: every unassigned ALU selector from 37 to 63 must give an all-zero result. The current suite applies only the assigned selectors 0 to 36. These are values of the ALU's `op` port defined by the component contract, not instruction encodings.
Prerequisites: Already witnessed: combinational observation of `result` through the public ports (smoke ADD), and selector decoding of all assigned codes 0 to 36 with a fixed nonzero operand pair (the ADD smoke test and the approved selector case).
New factor: Selector value in the unassigned range
Stimulus: Hold the same nonzero operand pair used by the existing selector-decoding case. Vary only `op` across the whole unassigned range, 37 to 63, and let the combinational output settle for each value.
Support/witness path: As support only, select an assigned operation already witnessed to give a nonzero result before entering the unassigned range. This shows that the later zero is produced by the selector change and is not an idle output. It adds no new coverage for that operation.
Public observations: For each unassigned selector, all 32 bits of `result` are resolvable and equal to zero. Each failure message identifies the selector value, the expected result and the observed result.
Forbidden: Do not access internal signals or assume a clock or reset. Do not change the operands during the sweep. Do not add shift-index, unary, comparison, arithmetic-boundary, Zicond zero-test or random-operand checks. Do not repeat the assigned-selector table. Do not treat these selector values as instruction encodings or assembly stimuli.

## Publica — incremento 3

Behavior: When the whole second operand is zero, CZEQZ drives zero and CZNEZ passes the first operand through to result.
Coverage gap: Zicond zero-condition branch (codes 35 and 36): no passing case drives a second operand that is entirely zero. CZEQZ has only been seen passing the first operand through, and CZNEZ only been seen forcing zero.
Prerequisites: Selector decoding of CZEQZ with a nonzero second operand (selector_decoding_non_add_codes); Selector decoding of CZNEZ with a nonzero second operand (selector_decoding_non_add_codes)
New factor: Zero-valued condition operand
Stimulus: Hold a nonzero first operand and set the second operand entirely to zero. Observe the CZEQZ selector and then the CZNEZ selector.
Support/witness path: No support sequence is needed. The ALU is combinational, and result directly shows the focal behavior after settling.
Public observations: With CZEQZ selected and a zero second operand, all bits of result are zero; With CZNEZ selected and a zero second operand, all bits of result equal the first operand
Forbidden: Access to internal signals or hierarchy; Use of clock or reset ports, which the entity does not have; Sweeping single-one values of the second operand or repeating with a zero first operand in this case; Adding shift, unary, comparison or arithmetic edge cases; Re-running the full selector table or the reserved selector sweep

## Publica — incremento 4

Behavior: A zero-counting operation on an operand with no set bits returns the full operand width.
Coverage gap: Edge case CLZ(0) = 32 and CTZ(0) = 32 has no public witness. The only CLZ and CTZ observations so far use an operand whose expected count is zero, so neither the full-width result nor any nonzero count has been shown.
Prerequisites: CLZ and CTZ selector decoding, witnessed by the passing selector table case; Public result observation after combinational settling, witnessed by the smoke and selector cases
New factor: All-zero operand for zero counting
Stimulus: Select each of the two zero-counting operations (leading and trailing) while the first operand has no set bits. Keep the second operand at a known value, since it plays no part in this behavior.
Support/witness path: No support transaction is needed. The unit is combinational, so driving the public inputs and sampling the result directly witnesses the behavior.
Public observations: result equals the full operand width for the leading-zero count; result equals the full operand width for the trailing-zero count
Forbidden: Walking a single set bit through the operand; Varying the second operand to test independence from it; Adding population count or extension and byte operations; Accessing internal signals; Using reserved or illegal selector encodings


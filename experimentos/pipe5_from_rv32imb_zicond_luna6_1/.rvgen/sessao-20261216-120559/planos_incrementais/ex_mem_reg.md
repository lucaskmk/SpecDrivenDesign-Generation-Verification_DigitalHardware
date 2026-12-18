## Publica — incremento 1

Behavior: Capture a valid transaction unchanged.
Coverage gap: Valid transaction capture with bubble deasserted
Prerequisites: none
New factor: Valid transaction capture
Stimulus: Present a valid transaction with bubble deasserted and distinct, nonzero payload values and independently chosen control values.
Support/witness path: None required.
Public observations: After the sampling event, valid_out is asserted and every payload and control output equals its corresponding input.
Forbidden: Do not inspect implementation internals.; Do not require behavior beyond the declared public interface.

## Publica — incremento 2

Behavior: A rising-edge capture with valid_in deasserted produces a bubble and clears every output, regardless of the driven payload and control inputs.
Coverage gap: valid_in gating when bubble is deasserted
Prerequisites: None. Existing valid-capture and bubble witnesses establish the baseline transaction and zero-output behavior.
New factor: valid_in deasserted while bubble is deasserted
Stimulus: Present a transaction with distinguishable nonzero payload fields and asserted controls while valid_in and bubble are both deasserted.
Support/witness path: None; the invalid transaction itself is the focal scenario.
Public observations: Require valid_out, rd_addr_out, result_out, reg_write_out, is_load_out, mem_write_out, mem_width_out, mem_addr_out, and store_data_out to be zero.
Forbidden: Do not inspect or require internal signals. Do not count this case as evidence for asynchronous reset, output hold, independent control capture, reserved-width capture, or clearing a prior transaction.

## Publica — incremento 3

Behavior: A valid transaction captures is_load_in='1' as is_load_out='1'.
Coverage gap: Valid capture with is_load_in asserted
Prerequisites: Valid transaction capture is already witnessed by lote-001-caso-01.
New factor: is_load_in asserted during valid capture
Stimulus: Use a valid transaction matching the passing valid-capture scenario, changing only is_load_in from deasserted to asserted.
Support/witness path: The existing valid-capture case establishes the prerequisite transaction path; do not count it as new coverage.
Public observations: valid_out is asserted after capture.; is_load_out is asserted after capture.
Forbidden: Do not require internal signals or implementation structure.; Do not claim asynchronous-reset timing, between-edge output hold, or other width encodings are covered by this case.

## Publica — incremento 4

Behavior: Pass through the reserved width encoding unchanged on a valid capture.
Coverage gap: A valid transaction’s reserved mem_width encoding is captured unchanged.
Prerequisites: Valid transaction capture has a passing public-port witness.
New factor: Reserved width encoding pass-through.
Stimulus: Capture a valid transaction with distinguishable payload fields and the reserved width encoding.
Support/witness path: Use the already-passing valid-capture case as the support witness; do not count its ordinary width pass-through as new coverage.
Public observations: valid_out indicates a valid capture.; mem_width_out exactly matches the reserved mem_width_in encoding.
Forbidden: Do not inspect internal signals or require implementation details.; Do not assert unrelated payload or control behavior as newly covered.


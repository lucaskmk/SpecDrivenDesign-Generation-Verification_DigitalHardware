## Publica — incremento 1

Behavior: reg_write_out is qualified by valid_in, so an invalid input suppresses the output write enable.
Coverage gap: An invalid input with reg_write_in asserted must not assert reg_write_out.
Prerequisites: The passing valid, write-enabled capture establishes the ordinary edge-capture path.
New factor: valid_in is deasserted while reg_write_in remains asserted.
Stimulus: Present one transaction with validity deasserted and write request asserted, using otherwise ordinary destination and data inputs.
Support/witness path: None required.
Public observations: After capture, observe valid_out deasserted and reg_write_out deasserted.
Forbidden: Do not inspect internals. Do not assert address or data preservation, test additional control pairs, enumerate values, or claim reset or between-edge stability coverage.

## Publica — incremento 2

Behavior: The component captures and outputs a zero destination address without suppressing it.
Coverage gap: Preservation of destination register x0
Prerequisites: A valid, write-enabled transaction is already witnessed by the smoke suite.
New factor: Zero destination preservation
Stimulus: A valid, write-enabled transaction with the destination set to the zero register.
Support/witness path: No additional support sequence is needed; use the already witnessed valid, write-enabled capture behavior and vary only the destination.
Public observations: rd_addr_out preserves the zero destination.
Forbidden: Do not require internal signals or hierarchy access.; Do not require register-file behavior or suppression of writes to x0.; Do not vary validity, write enable, or data as additional focal behaviors.

## Publica — incremento 3

Behavior: Capture the destination and data independently of the write request when the input is valid.
Coverage gap: Valid input with register writing disabled: destination and data must still be captured while the output write enable is low.
Prerequisites: A valid, write-enabled capture is already witnessed.; An invalid input with writing requested is already witnessed to suppress the output write enable.
New factor: Valid record capture with the write request disabled.
Stimulus: A valid WB record with a distinctive nonzero destination and data value, but with its register write request disabled.
Support/witness path: Use reset to establish known outputs, then use the targeted valid, write-disabled record. No prior data transaction is needed.
Public observations: The output is valid.; The output write enable is low.; The output destination and data equal the targeted input fields.
Forbidden: Do not require or inspect internal signals.; Do not treat destination zero as suppressing the component's write-enable output.; Do not count reset setup as newly covered behavior.

## Publica — incremento 4

Behavior: Outputs retain the previously captured record when an input changes between capture events.
Coverage gap: Between-edge stability: changes to inputs do not alter outputs before the next capture.
Prerequisites: A valid record has already been captured; the passing suite witnesses normal capture.
New factor: Between-edge stability
Stimulus: A captured valid record followed by a change to one input field during the output-hold interval.
Support/witness path: Use the shortest support sequence: establish a non-reset captured record, then change only the input data field without a capture event. Treat the initial capture as support, not new coverage.
Public observations: All four output fields remain equal to the previously captured record after the input change.
Forbidden: Do not require internal signals or hierarchy.; Do not claim coverage of asynchronous reset assertion, reset priority, or additional control-pair combinations.; Do not assert behavior beyond what is necessary to witness output stability.


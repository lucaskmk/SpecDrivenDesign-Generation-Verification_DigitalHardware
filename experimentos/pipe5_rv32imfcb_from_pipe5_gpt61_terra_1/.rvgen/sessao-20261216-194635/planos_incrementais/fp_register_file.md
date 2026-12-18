## Publica — incremento 1

Behavior: An enabled write stores a raw value in the selected register.
Coverage gap: An enabled write to an interior FP register has no public-port witness.
Prerequisites: The current suite witnesses zero on rs1_data for f0 during asserted reset.; No successful write or stored nonzero value is currently witnessed.
New factor: Enabled register write
Stimulus: An enabled write of a nonzero raw pattern to an interior FP register, observed through one read port.
Support/witness path: Assert reset first. After the write edge, change write_data without another edge so that the readback witnesses the stored value rather than a direct write-data path. Treat this change as support, not additional coverage.
Public observations: After propagation settles, the selected read output equals the complete value presented at the write edge.
Forbidden: Inspecting internal signals or register arrays.; Counting the support transaction as separate coverage.; Requiring exhaustive indices or data patterns.

## Publica — incremento 2

Behavior: A disabled write leaves the selected register unchanged.
Coverage gap: Suppression of a write when write_enable is inactive.
Prerequisites: Reset has a public-port witness for clearing a selected register.; An enabled write to an interior register has a public-port witness.
New factor: Inactive write_enable at a rising edge.
Stimulus: A disabled write of a nonzero raw pattern to a reset-cleared interior register.
Support/witness path: Reset the register file, then attempt the write with reset inactive. After the edge, remove the nonzero write data without another edge and read the selected destination through the first read port. Reset and readback are support, not newly covered behaviors.
Public observations: The selected destination reads zero after the disabled write attempt.
Forbidden: Accessing internal signals or storage.; Counting support behavior as new coverage.; Adding unrelated register, port, or data-pattern cases.

## Publica — incremento 3

Behavior: A read returns the stored value while different write data is pending for the selected register.
Coverage gap: Absence of write-data bypass before an enabled write.
Prerequisites: The smoke test witnesses asynchronous reset on the first read port at f0.; The first approved case witnesses an enabled interior-register write on the first read port.; The second approved case witnesses a disabled write preserving a reset-zero interior register on the first read port.; The current suite does not assert the other read outputs or test populated-register retention.
New factor: No internal write-data bypass
Stimulus: An enabled write interface presents a nonzero pattern for a reset-cleared interior register selected by a read port.
Support/witness path: Support: reset the register file and select the interior register on the first read port. Present the pending write data and observe the read output before any active write edge.
Public observations: The selected read output remains the reset value, not the pending write data.
Forbidden: Accessing internal signals or storage; Counting the support reset as new coverage; Requiring an enabled write to complete

## Publica — incremento 4

Behavior: An enabled write to f0 stores a nonzero value that is readable through a public read port.
Coverage gap: Writable f0
Prerequisites: The suite witnesses reset returning zero on rs1_data for f0.; It witnesses an enabled write and exact readback of one raw pattern at an interior register.; It witnesses a disabled write leaving a reset-zero interior register unchanged.; It witnesses no pending write-data bypass on rs1_data before an enabled write.; The remaining reset-priority, independent-read, retention, collision, and special-pattern strategy claims do not yet have adequate public-port evidence.
New factor: f0 is writable
Stimulus: An enabled write of a nonzero raw value to f0, selected by the first read port.
Support/witness path: Assert reset as support, perform the enabled write, then remove the pending write value from the input before observing the first read port.
Public observations: rs1_data returns the written value for f0.
Forbidden: Do not inspect implementation internals.; Do not count the reset or support sequence as newly covered behavior.; Do not require exhaustive register or data-pattern enumeration.


## Publica — incremento 1

Behavior: A write-enabled, nonzero destination retains its old value before the write commits and presents the new stored value afterward.
Coverage gap: Synchronous write timing: a nonzero register changes from its stored value to the write-data value only when the write commits.
Prerequisites: The passing suite provides a reset-edge witness and shows a nonmatching read remains zero after reset. It also demonstrates a matching asynchronous bypass on rs1; bypass must be disabled for this case.
New factor: Synchronous write timing
Stimulus: Use a writable nonzero destination whose stored value is known, enable a write of a distinct value to it, and observe that destination through the public read ports before and after the write commits.
Support/witness path: Use reset to establish a known stored value, then select the destination on both read ports. Treat reset only as support, not as new coverage.
Public observations: Before commit, both read outputs show the old stored value; after commit, both show the write-data value.
Forbidden: Do not inspect internal register state, require undeclared ports, or claim write-enable, x0 suppression, or bypass interaction coverage from this case.

## Publica — incremento 2

Behavior: Both asynchronous read ports return zero when selecting x0, with bypass disabled.
Coverage gap: x0 read selection returns zero
Prerequisites: None; x0 is defined to read as zero regardless of stored register contents.
New factor: x0 hardwired read
Stimulus: Select x0 on both read ports with bypass disabled.
Support/witness path: None.
Public observations: Both public read-data outputs are zero.
Forbidden: Do not inspect internal register storage or claim evidence for x0 write suppression or x0 bypass suppression.

## Publica — incremento 3

Behavior: Reads of x0 remain zero when WB-to-ID bypass is enabled for x0.
Coverage gap: x0 bypass suppression: an enabled bypass addressed to x0 must not change either x0 read output, even when bypass data is nonzero.
Prerequisites: Both read ports publicly return zero for x0 with bypass disabled.; An enabled, matching bypass is publicly observable on a nonzero register address.
New factor: Suppression of bypass to x0.
Stimulus: With reset deasserted, select x0 on both read ports and enable bypass with its address set to x0 and its data nonzero. Observe both read outputs.
Support/witness path: Existing x0-read case witnesses zero on both ports with bypass disabled.; Existing bypass-smoke case witnesses an enabled matching bypass and a nonmatching read port.; No additional support sequence is needed.
Public observations: Both rs1_data and rs2_data remain zero while both read addresses select x0, bypass is enabled for x0, and bypass data is nonzero.
Forbidden: Do not require internal signals or hierarchy.; Do not infer stored-register contents or require exhaustive register enumeration.

## Publica — incremento 4

Behavior: rd_write = '0' suppresses writes.
Coverage gap: A write-disabled selection does not change a previously stored nonzero register.
Prerequisites: A known nonzero register value can be established and read back; synchronous write timing already has a passing witness.
New factor: Write suppression when rd_write = '0'.
Stimulus: A previously stored nonzero register is selected for reading while write inputs select a destination and data with rd_write disabled.
Support/witness path: Use the public write interface to establish a known nonzero stored value and confirm it through a read port. Treat this only as support, not new coverage.
Public observations: The previously stored value remains unchanged when observed through its read address.
Forbidden: Do not require internal state or hierarchy.; Do not count the support write as new coverage.; Do not add unrelated assertions or exhaustive register enumeration.


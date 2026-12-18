## Publica — incremento 1

Behavior: A selected nonzero register retains its old value while a write is pending and returns rd_data after the synchronous update.
Coverage gap: A write-enabled write to a nonzero register taking effect synchronously; the suite has no accepted-write witness.
Prerequisites: The public read ports can observe a selected register.; The suite observes zero on rs1_data for x1 and on rs2_data for x0 while reset is asserted; it does not establish that a stored nonzero value is cleared by reset.
New factor: Synchronous write acceptance
Stimulus: Select one writable nonzero register for readback and present a write-enabled distinct pattern for that destination; compare its value before and after the synchronous update.
Support/witness path: Use reset only to establish a zero baseline for the selected register, and use that register's public read output to observe the baseline and subsequent write. Do not count reset clearing as newly covered.
Public observations: The selected register reads as zero before the pending write takes effect.; The selected register reads as the presented pattern after the synchronous update.
Forbidden: Do not inspect internal register-array state or require hierarchy.; Do not claim reset clears a previously stored nonzero value from the current suite.; Do not add a second destination, read-port independence, write-disable, or x0-write-suppression behavior to this case.

## Publica — incremento 2

Behavior: An enabled write targeting x0 does not change its read value.
Coverage gap: x0 write suppression
Prerequisites: None; x0 write suppression is directly observable through the public read ports.
New factor: Suppression of writes targeting x0
Stimulus: Assert rd_write with rd_addr selecting x0 and nonzero rd_data, while both read addresses select x0.
Support/witness path: None; no support sequence is needed.
Public observations: Both rs1_data and rs2_data remain zero after the write opportunity.
Forbidden: Do not inspect internal state or require preservation of another register as part of this case.

## Publica — incremento 3

Behavior: A low rd_write suppresses a register update.
Coverage gap: Write enable: a nonzero destination is unchanged when rd_write is low.
Prerequisites: A passing public-port witness that an enabled write updates a nonzero register.
New factor: rd_write = '0' suppresses the update.
Stimulus: Use a nonzero register with an established value, present different write data for that destination while rd_write is low, and observe the register.
Support/witness path: Within the case, establish the register value with an enabled write and confirm it through rs1_data before testing the disabled write. Treat this setup as support, not new coverage.
Public observations: rs1_data returns the established value after the disabled write opportunity.
Forbidden: Do not require internal signals or hierarchy access.; Do not make reset behavior, address-selection coverage, or additional register destinations part of the focal assertion.

## Publica — incremento 4

Behavior: A read output reflects its selected register when its address changes.
Coverage gap: Asynchronous read-address selection on a read port is not yet witnessed by changing a read address and observing the selected value.
Prerequisites: Synchronous write acceptance has a passing witness, so a nonzero register can be initialized with a known value.; Reads of x0 have a passing witness, providing a known contrasting value.
New factor: Asynchronous read-address selection
Stimulus: Select x0 and one initialized nonzero register successively on rs1_addr.
Support/witness path: Initialize one nonzero register through a synchronous write; use the established x0 behavior as the contrasting selection. Treat initialization and x0 behavior as support, not new coverage.
Public observations: rs1_data reflects the initialized value when rs1_addr selects that register and zero when rs1_addr selects x0.; The output follows the address selection without a write stimulus or state change accompanying that selection.
Forbidden: Do not require internal signals or hierarchy.; Do not claim coverage of representative low/interior/high address selection, concurrent independent reads, or asynchronous reset of previously stored values.


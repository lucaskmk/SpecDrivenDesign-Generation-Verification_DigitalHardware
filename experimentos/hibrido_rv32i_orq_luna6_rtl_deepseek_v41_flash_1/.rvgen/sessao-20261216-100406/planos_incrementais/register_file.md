## Publica — incremento 1

Behavior: Writes to x0 have no effect on its readable value.
Coverage gap: x0 remains zero when an enabled write is addressed to x0
Prerequisites: The passing suite witnesses rs1_data reading zero from x0 with writes disabled.
New factor: x0 immunity to an enabled write
Stimulus: Scenario class: attempt an enabled write addressed to x0 with nonzero write data while selecting x0 on a read port.
Support/witness path: None required; the existing x0 read witness provides the baseline.
Public observations: The selected x0 read output remains zero.
Forbidden: Do not require implementation internals.; Do not treat this case as evidence that writes to nonzero registers work or that other registers retain their values.

## Publica — incremento 2

Behavior: When writing is enabled, a rising edge with reset deasserted updates the addressed nonzero register to the supplied data.
Coverage gap: Enabled synchronous write to a nonzero register with public readback
Prerequisites: None beyond the declared public ports. The existing suite exercises a rising edge, but does not witness a write to a nonzero register.
New factor: Enabled write to a nonzero register
Stimulus: Write a distinct pattern to one nonzero register with writing enabled, then select that register on a read port.
Support/witness path: No support sequence is needed; the focal write establishes the value, and public readback observes it.
Public observations: After the permitted write, the selected read output equals the supplied write data.
Forbidden: Do not inspect internals or require hierarchy access. Do not add x0 cases, enumerate registers, or assert unrelated read-port, reset, retention, or timing behaviors.

## Publica — incremento 3

Behavior: A nonzero register selected by rs2_addr is presented on rs2_data.
Coverage gap: Second read-port selection: rs2_addr selects the value presented on rs2_data.
Prerequisites: An enabled write to a nonzero register is already witnessed.
New factor: rs2-port selection
Stimulus: Select a previously written nonzero register through the second read port.
Support/witness path: As support, write a known value to a nonzero register using the established enabled-write path. Then select that register through rs2_addr; do not count the support write as new coverage.
Public observations: After rs2_addr selects the written register and combinational settling occurs, rs2_data equals the value stored there, without requiring a clock edge for the read.
Forbidden: Do not inspect implementation internals.; Do not require a sweep of register addresses.; Do not assert unrelated write, reset, or first-read-port behaviors as newly covered.

## Publica — incremento 4

Behavior: With reset deasserted and rd_write low, a rising edge does not update the addressed register.
Coverage gap: Write-enable-low suppression: a rising-edge write attempt with rd_write low must leave an initialized nonzero register unchanged.
Prerequisites: An enabled write to a nonzero register followed by readback is already witnessed by lote-002-caso-01.
New factor: write-enable-low suppression
Stimulus: A disabled write directed at a previously initialized nonzero register.
Support/witness path: Establish a nonzero register value using the already-witnessed enabled-write behavior; use that value as the baseline. Do not count the baseline write as new coverage.
Public observations: The addressed register reads as the baseline value after the disabled write attempt.; Observe the value through a declared read port.
Forbidden: Do not require implementation internals or hierarchy access.; Do not claim coverage for asynchronous reset, same-address read/write timing, or independent simultaneous reads.


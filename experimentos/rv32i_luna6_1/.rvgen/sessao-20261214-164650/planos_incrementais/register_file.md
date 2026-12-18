## Publica — incremento 1

Behavior: With reset inactive and write enabled, a rising-edge write to a nonzero register updates that register; subsequent asynchronous reads return the written value.
Coverage gap: Successful enabled write to a nonzero register, with the written value visible through asynchronous reads.
Prerequisites: No prior behavioral witness is required; reset may be used only to establish a known starting state.
New factor: Successful enabled write to a nonzero register.
Stimulus: Write a known value to one representative nonzero register and select that register on both read ports.
Support/witness path: Use reset only as setup. Observe the written value through the declared read ports; do not count reset as newly covered.
Public observations: Both read outputs return the written value after the successful write.
Forbidden: Do not inspect internal registers or hierarchy.; Do not claim coverage of asynchronous reset clearing, write suppression, x0 write-ignore behavior, or independent read-port selection.

## Publica — incremento 2

Behavior: Each read output reflects its own selected register asynchronously.
Coverage gap: Asynchronous read selection by the two read ports
Prerequisites: An enabled write to x7 is already witnessed.; A read of x0 returning zero under reset is already witnessed.
New factor: Asynchronous read-address response
Stimulus: Use a known nonzero value in x7 and select x7 and x0 in opposite combinations across the two read ports, changing each selector independently.
Support/witness path: Support: use reset and an enabled write to x7 to establish known values for x0 and x7. Do not count that setup write as new coverage.
Public observations: After selecting x7 on a read port, that port returns the stored nonzero value without waiting for a clock transition.; The other port continues to reflect its own x0 selection.; Swapping the selections makes each output follow its corresponding address.
Forbidden: Do not inspect internal registers or hierarchy.; Do not enumerate or sweep register selectors.; Do not claim that the existing test with both ports selecting x7 demonstrates independent selection.

## Publica — incremento 3

Behavior: Write-enable gating: a disabled write does not change the selected register.
Coverage gap: A rising-edge write request with rd_write low must leave a previously stored nonzero register value unchanged.
Prerequisites: Successful enabled write is witnessed by test_enabled_write_visible_on_both_read_ports.; Reading the selected register through public ports is witnessed by both approved cases.
New factor: Disabled-write suppression
Stimulus: A previously established value in x7 is challenged by different write data while writes are disabled; public reads show that x7 retains its established value.
Support/witness path: Use the already-covered successful enabled-write behavior to establish a known x7 value, and read x7 through the public ports before observing the disabled-write case. Treat this as support, not new coverage.
Public observations: The public read output for x7 shows the established value after the disabled write request.
Forbidden: Do not inspect internal storage or require hierarchy access.; Do not claim coverage of asynchronous clearing after a populated register, reset priority over writes, ignored x0 writes, or no-write-between-sampling-events timing.; Do not enumerate registers or require exhaustive cases.

## Publica — incremento 4

Behavior: A write commits only on a rising edge.
Coverage gap: Write inputs changing without a rising edge must not change the stored register value.
Prerequisites: A successful write to x7 is already witnessed.; Asynchronous readback of x7 is already witnessed.
New factor: Edge-triggered write timing
Stimulus: With x7 preloaded, present different write data for x7 with rd_write enabled during a clock phase without a rising edge.
Support/witness path: Use the already-witnessed enabled write to preload x7 and its public readback to establish the starting value. Treat that preload as support, not new coverage.
Public observations: A read of x7 remains equal to its preloaded value while the changed write input has not been committed.
Forbidden: Do not inspect internal registers or require hierarchy.; Do not claim asynchronous reset clearing, reset-time write suppression, or ignored x0 writes are covered by this case.; Do not count the preload as newly covered behavior.


## Publica — incremento 1

Behavior: Same-address read/write timing
Coverage gap: Synchronous write timing: a pending enabled write must not be visible before it commits, and must be visible afterward.
Prerequisites: The existing reset witness provides a known zero value for a representative nonzero register.; The public interface includes the clock and write controls needed to request a write.
New factor: A same-address pending write becomes visible only when it commits.
Stimulus: Use a reset-known nonzero destination as the read address while an enabled write to that destination requests a distinguishable nonzero value.
Support/witness path: Rely on the existing reset witness for the destination's known initial value; deassert reset without treating that as new coverage.
Public observations: The selected read port returns the known old value while the write is pending.; The selected read port returns the requested value after the write commits.
Forbidden: Do not inspect internal register storage or hierarchy.; Do not count reset behavior or write-address/data routing as newly covered by this case.; Do not enumerate register indices or require exhaustive write/read testing.

## Publica — incremento 2

Behavior: A nonzero write request to x0 leaves x0 reading as zero.
Coverage gap: A write request targeting x0 is ignored during normal operation.
Prerequisites: Reset establishes known register state.; An ordinary write to a nonzero destination is already witnessed.
New factor: Ignoring a write to x0.
Stimulus: Request a nonzero write to x0 while reset is deasserted.
Support/witness path: Use reset to establish known state, then observe x0 through a declared read port after the write request commits.
Public observations: The selected read port returns zero for x0 after the request.
Forbidden: Do not rely on reset being asserted during the write request, since reset could mask whether the x0 write was ignored.; Do not inspect internal register state or require another register to retain its value as part of this focal case.

## Publica — incremento 3

Behavior: rs2_data asynchronously returns the value selected by rs2_addr.
Coverage gap: Asynchronous rs2 selection of a nonzero register; the current suite never observes a nonzero value through rs2_data.
Prerequisites: Reset has established known register state.; A nonzero register has been initialized with a distinguishable nonzero value.
New factor: Nonzero-register selection on the rs2 read port.
Stimulus: Select one initialized nonzero register on both read ports and use a distinguishable nonzero stored value.
Support/witness path: Support: establish known state with reset, then write a nonzero value to a representative nonzero register. Witness: select that register on rs2_addr and observe rs2_data; select it on rs1_addr as the reference for the same-address read comparison.
Public observations: rs2_data equals the initialized nonzero value.; rs1_data and rs2_data are equal when both addresses select the same register.
Forbidden: Do not inspect internal signals or require implementation structure.; Do not treat the support write as new coverage.; Do not require exhaustive register-index coverage.

## Publica — incremento 4

Behavior: A disabled write does not modify the addressed register.
Coverage gap: A write with rd_we = '0' leaves an initialized nonzero destination unchanged.
Prerequisites: Reset establishes known register state.; An enabled write can initialize and publicly expose a nonzero register value; this has a passing witness.
New factor: Write enable is deasserted.
Stimulus: Scenario class: a write-disabled request presents a different value for a previously initialized nonzero destination.
Support/witness path: Support: establish a known value in a representative nonzero register using the already-witnessed reset and enabled-write behavior. Do not count initialization as new coverage.
Public observations: The addressed register still reads as its initialized value after the disabled write transaction.
Forbidden: Do not inspect implementation internals.; Do not count the support initialization behavior as new coverage.; Do not enumerate register indices or values.


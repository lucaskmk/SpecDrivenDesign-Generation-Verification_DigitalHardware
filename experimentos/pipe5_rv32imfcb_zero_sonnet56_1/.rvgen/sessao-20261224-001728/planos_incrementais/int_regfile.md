## Publica — incremento 1

Behavior: Asserting reset overrides a pending bypass, so the matching read port presents zero instead of the pending write data.
Coverage gap: T1 reset priority over the write-through bypass: while reset is asserted, a read port that matches a pending write to a nonzero register must read zero. The current suite only witnesses the bypass with reset deasserted.
Prerequisites: Passing witness that a pending write to a nonzero register is bypassed to a matching read port with reset deasserted (smoke_write_through_bypass)
New factor: reset priority over bypass
Stimulus: A pending write of nonzero data to a nonzero register, with a read port addressing that same register, where the only change from the already witnessed bypass scenario is that reset is asserted. The observation is combinational and needs no write commit.
Support/witness path: Support only: the same pending-write and matching-read condition with reset deasserted shows the pending data on the port, which the existing smoke test already witnesses. Then assert reset and observe the same port. This support is not counted as new coverage.
Public observations: The matching read port shows zero while reset is asserted, although write enable, write address, write data and read address still select the pending nonzero write
Forbidden: Accessing internal signals or register storage; Claiming coverage of write commit, reset clearing of stored state, or write suppression at a clock edge during reset; Reserved, illegal or malformed instruction encodings; Exhaustive sweeps over addresses or data values; Changing any factor other than reset relative to the witnessed bypass scenario

## Publica — incremento 2

Behavior: With reset inactive, the write-through bypass is suppressed for register x0, so both read ports return zero while a nonzero write to x0 is pending.
Coverage gap: x0 edge case (T7/T8): a pending write addressed to x0 with nonzero data must not be bypassed to a read port that selects x0. The current suite shows bypass only for a nonzero register and zero output only under reset.
Prerequisites: A passing witness of same-cycle write-through bypass to a nonzero register with reset inactive (smoke_write_through_bypass, and the support phase of reset_overrides_pending_bypass).
New factor: Bypass suppression for destination register x0
Stimulus: With reset inactive and no clock edge, request a write of nonzero data whose destination is x0, while both read ports select x0.
Support/witness path: No stateful support is needed beyond driving all inputs to known values with reset inactive. The focal result is directly observable on the two combinational read ports, and the existing passing tests already witness that the bypass is active for a nonzero destination.
Public observations: rdata1 and rdata2 both read zero while the nonzero write to x0 is pending with reset inactive.
Forbidden: No access to internal signals or storage. No rising clock edge and no checks of committed state. No assertion of reset as the reason for the zero output. No nonzero destination or read address in the focal check. No address sweeps, multiple data patterns or randomized stimulus.

## Publica — incremento 3

Behavior: A rising clock edge with reset inactive, write enable active and a nonzero destination stores the write data, and the register keeps it after write enable is removed.
Coverage gap: Synchronous write commit (T2, T4, T5 step 4): no existing test applies a rising clock edge, so nothing shows that a value written to a nonzero register is stored and can be read without the bypass.
Prerequisites: Asynchronous reset gives a known cleared state (the reset test drives and releases it). A pending write to a nonzero register is visible on a read port (smoke and reset-priority tests). Write enable, address and data can be driven while the clock is manually held.
New factor: Retention of a value committed by a rising clock edge
Stimulus: From a cleared state with reset released, request a nonzero write to one ordinary nonzero register and commit it with a single manually driven rising edge. Return the clock low, disable writing, and read that register on one read port.
Support/witness path: Support only: apply an asynchronous reset to establish a known state. Before the write request, observe that the selected register reads zero, so the later nonzero value can only come from this commit. Then perform the focal commit and observe the register with write enable inactive.
Public observations: On the selected read port, the register reads zero before the write request. After the rising edge, with the clock low again and write enable inactive, it reads exactly the written data.
Forbidden: Do not use internal signals or hierarchy. Do not use a free-running clock. Do not verify the stored value while write enable is active. Do not add sweeps over addresses or data patterns, a second write, a reset after the commit, write-enable-disabled edge checks, or write-timing variations.

## Publica — incremento 4

Behavior: Deasserted write enable suppresses the write-through bypass, so a matching read port returns the stored value instead of `wdata`.
Coverage gap: T7 `we = 0` row: a read address matching a nonzero `waddr` with a differing `wdata` must not be bypassed while write enable is deasserted. No current test can detect a bypass that ignores `we`.
Prerequisites: Reset-cleared register state, and a visible bypass for a matching nonzero address with write enable asserted. Both already have passing public-port witnesses.
New factor: write-enable gating of the bypass
Stimulus: After reset is released, with no rising clock edge, select the same nonzero register on a read port and on the write address, present nonzero write data that differs from the stored value, and keep write enable deasserted.
Support/witness path: Support only: an asynchronous reset pulse establishes a known zero stored value for the selected register. No write or clock edge is needed.
Public observations: The read port addressing the selected register shows the stored reset value, not the presented write data.
Forbidden: No internal signal or hierarchy access. No rising clock edge or committed write. No sweep over addresses or data values. No additional factor such as address mismatch, x0, reset priority or write timing. Do not count the reset support as new coverage.


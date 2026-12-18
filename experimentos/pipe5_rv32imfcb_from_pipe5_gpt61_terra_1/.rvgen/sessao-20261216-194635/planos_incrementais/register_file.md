## Publica — incremento 6

Behavior: A write to x0 must not change its publicly readable value.
Coverage gap: Ignoring an enabled write to x0.
Prerequisites: Reset-value reading has a passing witness on the first read port.; An enabled write to a nonzero register has a passing witness.; Both read ports have passing witnesses for reading a stored nonzero value, including selection of the same register.
New factor: Suppression of writes to x0
Stimulus: An enabled write of nonzero data to x0, with both read ports selecting x0.
Support/witness path: Use asynchronous reset as initialization support; the write attempt and both public read outputs provide the witness.
Public observations: After the write is sampled and outputs settle, both read ports return zero.
Forbidden: Do not inspect internal storage or signals.; Do not treat initialization support as newly covered behavior.; Do not require CPU pipeline or ISA integration behavior from this interface.

## Publica — incremento 7

Behavior: A read of a nonzero destination returns its stored value, not pending write data, before the write edge.
Coverage gap: Read behavior before an enabled write takes effect
Prerequisites: Reset-state read on the first port has a passing witness.; An enabled nonzero write and readback on each read port have passing witnesses.; A disabled write to a reset-valued destination has a passing witness.; Same-register reads on both ports and an attempted write to x0 have passing witnesses.
New factor: No internal forwarding of pending write data
Stimulus: An enabled write with nonzero data targets a nonzero register whose stored value is still the reset value, while the first read port selects that destination.
Support/witness path: Support: reset the file, then deassert reset without a write edge. Present the pending write while the clock remains stable and allow the read output to settle.
Public observations: The selected read port returns the reset value rather than the pending nonzero data.
Forbidden: Do not inspect internal storage or forwarding signals.; Do not count CPU-level bypass or ISA integration as covered by this component case.

## Publica — incremento 8

Behavior: A falling edge leaves the selected register unchanged despite an enabled pending write.
Coverage gap: An enabled write must not occur on a falling clock edge.
Prerequisites: Reset-cleared reads have a public witness.; An enabled write to a nonzero register has a public witness.; A pending write does not forward to rs1 before a rising edge.
New factor: Falling-edge write suppression
Stimulus: An enabled write to a nonzero destination with pending data distinct from its stored value, while rs1 selects that destination.
Support/witness path: Support: reset the destination to zero and establish the pending write without a rising edge. Observe rs1 before and after a falling edge.
Public observations: rs1_data remains the reset-cleared value after the falling edge.
Forbidden: Do not inspect internal storage or signals.; Do not treat the support sequence as new coverage.; Do not require CPU pipeline or ISA integration through this entity.

## Publica — incremento 9

Behavior: Reset clears stored state without a clock edge.
Coverage gap: Asynchronous reset clearing a previously populated nonzero register
Prerequisites: The suite witnesses zero reads during asserted reset.; The suite witnesses enabled writes and readback through both ports.; The suite also witnesses disabled writes from reset state, same-register reads, ignored x0 writes, no pending-write forwarding on rs1, and no write on a falling edge.
New factor: Reset of previously populated state
Stimulus: A populated nonzero register subjected to asynchronous reset.
Support/witness path: Initialize the file and write a nonzero value to one nonzero register. Confirm that value through a read port. Assert and deassert reset without an intervening clock edge.
Public observations: The selected register reads zero while reset is asserted.; It still reads zero after reset is deasserted, without an intervening clock edge.
Forbidden: Do not inspect internal state.; Do not count the support write as new coverage.; Do not add simultaneous writes, multiple populated registers, or CPU integration behavior to this case.


## Publica — incremento 1

Behavior: Writes to x0 do not change its readable value.
Coverage gap: An enabled write targeting x0 is ignored.
Prerequisites: Reset is inactive so the write is not suppressed by reset.
New factor: Ignore writes targeting x0.
Stimulus: Attempt an enabled write of a nonzero value targeting x0 while selecting x0 for observation.
Support/witness path: Use reset to establish a known state, then release it; treat this only as setup, not newly covered behavior.
Public observations: The x0 read output remains zero after the attempted write.
Forbidden: Do not inspect internal registers or hierarchy.; Do not require assertions about unrelated registers or behaviors.

## Publica — incremento 2

Behavior: A nonzero destination updates on a qualifying write edge.
Coverage gap: A qualifying enabled write to a nonzero register is not yet witnessed.
Prerequisites: A known-zero destination, established by the passing reset-output witness.
New factor: Synchronous write timing
Stimulus: An enabled write of a nonzero pattern to a previously zero representative nonzero register while that register is selected for reading.
Support/witness path: None beyond the existing reset-cleared-state witness; the destination's public read output is the witness.
Public observations: The selected read output retains its old zero value before the qualifying edge and shows the written pattern afterward.
Forbidden: Do not inspect internal register storage.; Do not count the supporting reset state as new coverage.; Do not claim write-enable rejection, independent asynchronous address selection, or asynchronous clearing of previously written state.

## Publica — incremento 3

Behavior: A write is suppressed when rd_write is low.
Coverage gap: A write with rd_write low does not update a nonzero destination.
Prerequisites: Reset can establish a known zero value for x7.; The public read ports can observe x7.
New factor: Write suppression when rd_write is low.
Stimulus: Use x7 as the selected destination, present a nonzero write value while write enable is low, and check that x7 remains zero.
Support/witness path: Use asynchronous reset to establish x7 as zero; the reset setup is support only and is not counted as newly covered behavior.
Public observations: The read output selecting x7 is zero after reset.; The read output selecting x7 remains zero after the disabled-write transaction.
Forbidden: Do not inspect implementation internals.; Do not require any ports beyond the declared register_file interface.; Do not enumerate destinations or data values.

## Publica — incremento 4

Behavior: Each read output follows its own selected register without waiting for a clock transition.
Coverage gap: Asynchronous read response to a read-address change
Prerequisites: An enabled write to x7 establishes a known nonzero value; this write behavior already has a passing witness.
New factor: Asynchronous response to a read-address change
Stimulus: With x7 holding a known nonzero value, change one read port from x7 to x0 while the other read port remains selected on x7.
Support/witness path: Use the already-witnessed enabled write to initialize x7.; Use x0 as the alternate selection; its zero-read behavior already has a passing witness.
Public observations: After the address change settles, the changed port reads zero while the held port still reads the known nonzero x7 value.; No clock transition occurs during the address change.
Forbidden: Do not count the support write or x0 behavior as newly covered.; Do not require internal signals or hierarchy.; Do not add a case that only repeats an enabled write to a different register.


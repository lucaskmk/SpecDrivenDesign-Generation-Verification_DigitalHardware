## Publica — incremento 1

Behavior: Asserting reset clears a previously stored register without waiting for a clock edge.
Coverage gap: Asynchronous reset clearing of a previously stored nonzero register is not witnessed; the existing reset check observes zero without first establishing stored state.
Prerequisites: A known nonzero value must be stored and observed before reset assertion; use a support write to establish this.
New factor: Asynchronous clearing of previously stored state
Stimulus: Establish a known nonzero register value, stop clock activity, then assert reset and observe that register through a read port.
Support/witness path: Support: write a nonzero value to one nonzero address and read it back to establish the pre-reset state. Focal witness: assert reset without a clock edge and read the same address.
Public observations: Before reset, the selected read port returns the established nonzero value. After reset assertion settles, the same read port returns zero without a clock edge.
Forbidden: Do not inspect hierarchy or internal state, require a scan of all addresses, or count the support write as newly covered behavior.

## Publica — incremento 2

Behavior: Hardwired-zero behavior for writes to x0.
Coverage gap: A write to address zero is ignored.
Prerequisites: Reset-established zero state; reset assertion and zero reads already have passing witnesses.
New factor: Writes to x0 are ignored.
Stimulus: With reset inactive, present a write-enabled transaction carrying nonzero data and targeting address zero.
Support/witness path: Use reset to establish a known baseline, then make the x0 write attempt. No register preload is needed for the focal witness.
Public observations: Both read ports select address zero and return zero after the write attempt.
Forbidden: Do not inspect internals, enumerate addresses or data values, or claim coverage of nonzero-register preservation, asynchronous read-address changes, write-enable suppression, or reset priority over writes.

## Publica — incremento 3

Behavior: A write-disabled transaction does not modify the addressed register.
Coverage gap: A write with write_enable low leaves a previously stored nonzero register unchanged.
Prerequisites: The suite establishes a known reset-zero baseline.; The suite witnesses storing and reading back a nonzero register.
New factor: Write-disabled transaction
Stimulus: A known nonzero register is targeted by a write-disabled transaction carrying a distinguishable replacement value.
Support/witness path: Use reset to establish a known baseline, then store and publicly read back a nonzero register. The preload is support only. After the write-disabled transaction, read the same register to witness the focal behavior.
Public observations: The selected read port returns the preloaded value after the write-disabled transaction.
Forbidden: Do not require internal state or hierarchy access.; Do not count the support preload as new coverage.; Do not assert unrelated register-retention behavior.

## Publica — incremento 4

Behavior: Read port 2 selects the value stored at its nonzero address without waiting for a clock edge.
Coverage gap: Asynchronous nonzero-address selection on read port 2
Prerequisites: Reset-established known state.; A known nonzero register value, established by a support write and publicly observed.
New factor: Nonzero address selection on read port 2
Stimulus: With a known nonzero register established, vary only read port 2's selection between address zero and that register while keeping the clock stationary.
Support/witness path: Use reset to establish a known baseline, then write a known value to one nonzero register. Treat the write and its verification as support, not as newly covered behavior.
Public observations: read_data2 is zero when it selects address zero.; read_data2 reflects the known stored value when it selects the nonzero register, without a clock edge.
Forbidden: Do not require implementation internals.; Do not scan or enumerate all register addresses.; Do not add simultaneous independent-read behavior as a second focal behavior.


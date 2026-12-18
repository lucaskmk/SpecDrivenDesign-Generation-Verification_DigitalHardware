## Publica — incremento 1

Behavior: When reset is inactive and write enable is active, a synchronous write targeting a non-zero register stores the full 32-bit input data verbatim so that selecting that register on the first read port outputs the written value.
Coverage gap: Synchronous write commitment of a full 32-bit value to a writable register when reset is inactive and write enable is asserted
Prerequisites: Asynchronous active-high reset clears the register output to zero (witnessed by test_reg_file_async_reset)
New factor: Synchronous write commitment to a writable register
Stimulus: From a reset-cleared state with reset deasserted, select a representative writable non-zero register index with write enable active and a non-zero full-width data word spanning both low and high bit positions, qualify the synchronous write, and select that same register index on the first read port.
Support/witness path: Support: assert and release asynchronous reset to establish a known cleared state, then drive rs1_addr with the written register index to observe the stored word on rs1_data.
Public observations: rs1_data reflects the exact 32-bit value provided on rd_data after the synchronous write to the writable register completes
Forbidden: Inspecting internal register storage or non-port signals; Combining unrelated control classes such as x0 write suppression, write-enable disable hold, dual-port independence, or reset-over-write priority in this case; Exhaustively enumerating register indices or 32-bit data patterns

## Publica — incremento 2

Behavior: An active synchronous write targeting register x0 with non-zero write data is ignored, so register x0 continues to read as zero.
Coverage gap: Hardwired-zero invariant for register x0 under an active write targeting register x0
Prerequisites: Asynchronous reset baseline and basic synchronous write observed through read port one, both already witnessed by the passing suite.
New factor: Hardwired-zero write suppression on register x0
Stimulus: From a cleared state with reset inactive, present an active write carrying non-zero data directed to register x0, then address register x0 on read port one.
Support/witness path: Support: apply and release asynchronous reset to establish a known cleared baseline, then select register x0 on read port one after the write attempt to witness the stored value.
Public observations: Read data on port one remains zero when register x0 is addressed after the active write attempt.
Forbidden: Do not inspect internal signals or hierarchy, do not combine write-enable gating, reset-over-write priority, or dual-port sweeps in this case, and do not enumerate multiple registers or data patterns.

## Publica — incremento 3

Behavior: Reading a populated writable register asynchronously through rs2_addr to rs2_data produces its stored 32-bit value independently of the register selected on rs1_addr
Coverage gap: Independent asynchronous read routing on the second read port (rs2_addr to rs2_data) while rs1_addr addresses a distinct register
Prerequisites: Asynchronous active-high reset clears registers to zero (test_reg_file_async_reset); Synchronous write commits a full 32-bit value to a writable non-zero register (test_reg_file_sync_write_rs1)
New factor: Asynchronous read routing from rs2_addr to rs2_data independent of rs1_addr
Stimulus: A single writable non-zero register populated with a representative non-zero data value, then selected on the second read port address while the first read port address selects a different cleared register
Support/witness path: Support: clear the register file via asynchronous reset and commit a representative non-zero value to one writable register using an already-verified synchronous write. Witness: select that populated register on rs2_addr while keeping rs1_addr on a different cleared register and observe the read ports asynchronously.
Public observations: rs2_data asynchronously outputs the exact 32-bit value written to the register selected by rs2_addr; rs1_data continues to output zero for the distinct cleared register selected by rs1_addr, confirming port independence
Forbidden: Do not access internal register storage signals or implementation hierarchy; Do not sweep all 32 register addresses or enumerate register pairs; Do not combine write-enable gating, same-cycle read-during-write ordering, or reset-over-write priority in this case

## Publica — incremento 4

Behavior: When rst is deasserted and we is deasserted, a writable non-zero register retains its previously stored value even when rd_addr targets that register with a distinct rd_data value.
Coverage gap: Write-enable gating hold behavior when we is deasserted while rst is inactive
Prerequisites: Asynchronous active-high reset clears registers (witnessed by test_reg_file_async_reset); Synchronous write to a writable non-zero register with asynchronous readback on rs1_data (witnessed by test_reg_file_sync_write_rs1)
New factor: Write-enable gating with we deasserted preserves stored register state
Stimulus: A scenario in which reset is inactive, a single writable non-zero register holds a previously stored non-zero value, and a subsequent write transaction targets that same register with write enable deasserted and a distinct non-zero data value.
Support/witness path: Support sequence establishes a cleared state via rst and populates one writable non-zero register with an initial non-zero value using an enabled write (already witnessed); public observation reads that same register via rs1_addr and rs1_data after the write-disabled transaction.
Public observations: rs1_data retains the initially stored non-zero value rather than adopting the distinct rd_data when rs1_addr selects the target writable register after the transaction with we deasserted
Forbidden: Do not inspect or depend on internal DUT signals, register arrays, or hierarchy; Do not bundle falling-edge non-commit, reset-over-write priority, or same-cycle read-during-write bypass checks into this case; Do not enumerate multiple registers or multiple data patterns; Do not count the support write as newly covered behavior


## Publica — incremento 1

Behavior: When reset is inactive and write enable is active, a synchronous write updates the addressed non-zero general-purpose register with the driven input data, making that value observable on the first combinational read port.
Coverage gap: Synchronous write operation to a writable general-purpose register with write enable active while reset is inactive
Prerequisites: Asynchronous active-high reset clears the first read port to zero, as witnessed by test_reg_file_reset.
New factor: Synchronous write to a non-zero general-purpose register with write enable active
Stimulus: Starting from a reset-cleared state, deassert reset, select a single non-zero general-purpose register as both the write destination and the first read source, drive a non-zero data value with write enable active, and complete a synchronous write cycle.
Support/witness path: Direct observation on the first combinational read port addressed to the written register after deasserting reset; no separate support sequence is required.
Public observations: After the synchronous update completes, the first read port data output matches the non-zero input data driven to the selected general-purpose register.
Forbidden: Do not access internal register storage or hierarchical signals.; Do not combine write-enable gating, zero-register write protection, second read port checks, or read-before-write hazard checks into this case.; Do not enumerate multiple registers or data patterns.

## Publica — incremento 2

Behavior: Writing non-zero data to register zero while write enable is asserted is ignored so register zero continues to read zero.
Coverage gap: Hardwired zero register write protection
Prerequisites: Asynchronous reset zeroing on rs1_data (test_reg_file_reset) and synchronous register write observable on rs1_data (test_reg_file_sync_write_rs1_read).
New factor: Destination address selects register zero
Stimulus: Scenario class in which reset is inactive, write enable is active with non-zero write data directed to register zero, and the first read port selects register zero.
Support/witness path: Support sequence establishes known initial state via reset deassertion before presenting the write targeting register zero and observing the first read port output.
Public observations: rs1_data outputs zero when rs1_addr selects register zero following the write attempt.
Forbidden: Do not inspect internal registers; do not combine additional untested factors such as write-enable gating, rs2_data observation, read-before-write timing, or reset write suppression.

## Publica — incremento 3

Behavior: When rst is inactive and reg_write is deasserted, presenting new write data targeting a previously written non-zero register leaves the stored register value unchanged.
Coverage gap: Write enable gating when reg_write is deasserted (reg_write = '0' preserves stored register state)
Prerequisites: Asynchronous reset clearing registers (test_reg_file_reset); Synchronous write to a non-zero register observable on rs1_data (test_reg_file_sync_write_rs1_read)
New factor: Write-enable gating with reg_write deasserted
Stimulus: Support sequence establishes a non-zero value in a non-zero general-purpose register while reset is inactive and write enable is asserted. Focal stimulus then drives a distinct non-zero value on rd_data targeting the same register on rd_addr with reg_write deasserted and reset inactive, while selecting that register on rs1_addr.
Support/witness path: Use the verified synchronous write path with reg_write asserted as support to establish non-zero state in the target register, then observe the preserved value through rs1_data.
Public observations: rs1_data preserves the previously stored non-zero value instead of updating to the newly driven rd_data value
Forbidden: Combining falling-edge write suppression in the same case; Asserting rst during the focal phase; Testing rs2_data or simultaneous multi-register aliasing; Accessing internal register storage signals

## Publica — incremento 4

Behavior: When reset is inactive, rs2_data outputs the 32-bit value stored in the general-purpose register selected by rs2_addr.
Coverage gap: Second combinational read port (rs2_data) outputting a stored non-zero register value
Prerequisites: Asynchronous reset clears architectural state (witnessed by test_reg_file_reset); Synchronous write stores a non-zero 32-bit value into a non-zero register (witnessed by test_reg_file_sync_write_rs1_read)
New factor: Reading stored non-zero register state through the rs2_data port
Stimulus: A scenario class in which reset is inactive, write enable is active for a non-zero general-purpose register with a non-zero data value, and rs2_addr selects that same target register while rs1_addr selects the zero register.
Support/witness path: Support sequence applies asynchronous reset and performs a synchronous write of a non-zero value into the target non-zero register so that non-zero state exists to be witnessed on rs2_data.
Public observations: rs2_data equals the non-zero 32-bit value stored in the register selected by rs2_addr
Forbidden: Accessing internal signals or register array storage outside declared entity ports; Combining additional untested factors such as dual simultaneous non-zero reads, combinational address switching without a write, falling clock edge sensitivity, reset write suppression, or read-before-write hazard; Asserting support-only behaviors as newly covered evidence


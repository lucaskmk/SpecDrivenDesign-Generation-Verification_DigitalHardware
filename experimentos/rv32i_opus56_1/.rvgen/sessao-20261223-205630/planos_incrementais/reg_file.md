## Publica — incremento 1

Behavior: With reset deasserted and write enable active, a rising clock edge stores the full 32-bit rd_data word in the selected nonzero register, and the asynchronous read port addressing that register then returns it.
Coverage gap: Committed write to a nonzero register (write control row rst=0, rising edge, we=1, nonzero rd_addr). The current suite only shows a nonzero register reading zero on port 1 under asynchronous reset. No test shows that a register can store a value, so an implementation with outputs stuck at zero would pass.
Prerequisites: Asynchronous reset makes a nonzero register read as zero on read port 1 (witnessed by test_reset_clears_read_port)
New factor: Commit of an enabled write to a nonzero register
Stimulus: Starting from the reset state with reset released away from a rising edge, request one enabled write of a nonzero, bit-asymmetric data word to a single representative nonzero register, while read port 1 addresses that same register. Keep read port 2 on a fixed resolved address and all inputs resolved throughout.
Support/witness path: Support only: asynchronous reset establishes the known zero state, and read port 1 addressing the destination register is the public witness of the stored word. Neither reset behavior nor read-port behavior is counted as newly covered.
Public observations: After the write commits and outputs settle, rs1_data equals the complete 32-bit word supplied on rd_data
Forbidden: Accessing internal signals, the register array or any hierarchy below the public ports; Claiming coverage of disabled writes, writes to x0, absence of write-to-read bypass, write isolation, port independence, reset priority or consecutive writes; Enumerating registers, data patterns or address pairs; Using a zero data word, which cannot be distinguished from the reset state; Changing reset, write enable, destination address or write data at the same instant as a rising clock edge; Removing or weakening the existing reset smoke test

## Publica — incremento 2

Behavior: When write enable is inactive, a nonzero destination register retains its contents even though a different data word is presented to the write port.
Coverage gap: Write control with write enable inactive: no passing test shows that a write opportunity with we deasserted, reset inactive and a nonzero destination leaves the register unchanged (T4, disabled half). The current suite only witnesses the reset read value on port 1 and an enabled write to a nonzero register read on port 1. A design that ignores we and always writes would pass it.
Prerequisites: Reset makes a nonzero register read as zero on read port 1 (witnessed by test_reset_clears_read_port and by the setup check of test_enabled_write_commits_to_nonzero_register); An enabled write commits the full word to a nonzero register, visible on read port 1 (witnessed by test_enabled_write_commits_to_nonzero_register)
New factor: Write enable inactive during an otherwise valid write opportunity
Stimulus: From the known cleared state after reset release, present a nonzero destination register and a nonzero data word that differs from the register's current contents, keep write enable inactive through one write opportunity, and observe that same register on read port 1.
Support/witness path: Support only: reset establishes the known zero contents, and read port 1 addresses the destination register to expose its contents before and after the disabled write opportunity. Neither the reset nor the read path counts as newly covered.
Public observations: rs1_data equals the known cleared value before the disabled write opportunity; rs1_data still equals that same value after the disabled write opportunity, not the word presented on rd_data
Forbidden: Accessing internal signals, the register array or any hierarchy below the public ports; Asserting reset during the disabled write opportunity, since reset would mask the effect of write enable; Using register x0 as the destination, since its ignored writes would mask the effect of write enable; Presenting a data word equal to the register's current contents, since an erroneous write would be undetectable; Driving unresolved values on we or rd_addr; Adding focal checks for x0, read port 2, port independence, write-to-read bypass, write isolation or reset of nonzero contents; Enumerating multiple registers or data words

## Publica — incremento 3

Behavior: An enabled write whose destination is x0 is ignored, so x0 still reads as zero after the write opportunity.
Coverage gap: T5 / Rule 2: no test performs an enabled write with x0 as the destination. Existing writes target only a nonzero register, so the behavior-changing destination class 'address zero' has no public-port witness.
Prerequisites: Reset yields a zero read on port 1: witnessed by test_reset_clears_read_port; An enabled write commits a full word to a nonzero register and is visible on port 1: witnessed by test_enabled_write_commits_to_nonzero_register; Write enable gates the commit: witnessed by test_disabled_write_retains_nonzero_register
New factor: The destination of an enabled write is x0 instead of a nonzero register
Stimulus: From a known reset state with reset released, select x0 on read port 1 and present one enabled write of a nonzero word to destination x0. All other conditions match the already witnessed enabled write to a nonzero register.
Support/witness path: Support only: reset establishes known contents, and read port 1 addressing x0 is the public witness for the ignored write. The reset and the port 1 read are not counted as new coverage.
Public observations: rs1_data is zero while x0 is addressed and the enabled write is pending, before it can commit; rs1_data is still zero while x0 is addressed after the enabled write opportunity, although rd_data is nonzero
Forbidden: Accessing the internal register array or any undeclared signal; Repeating the enabled or disabled write to a nonzero register as a focal check; Adding claims about read port 2 independence, write isolation across other registers, bypass, reset priority or retention; Sweeping registers, addresses or data patterns; Driving unresolved values on any input

## Publica — incremento 4

Behavior: Read port 2 returns the full current word of the nonzero register selected by rs2_addr.
Coverage gap: Read port 2 has no witness: no existing test checks rs2_data, so nothing shows that rs2_addr selects a register or that rs2_data returns its contents (Rule 5, Address encoding, T1 port 2 side).
Prerequisites: Reset establishes known zero contents, as observed on port 1 by test_reset_clears_read_port and by the setup check of test_enabled_write_commits_to_nonzero_register; An enabled write commits a full word to a nonzero register, witnessed on port 1 by test_enabled_write_commits_to_nonzero_register; x0 reads as zero on port 1, witnessed by test_enabled_write_to_x0_is_ignored
New factor: Register read through port 2
Stimulus: From a reset state, commit one enabled write of a nonzero, bit-asymmetric word to a single nonzero register. With writes then disabled, select that register on read port 2 while read port 1 selects x0.
Support/witness path: Support only: reset gives known zero contents, and one enabled write places a distinguishable word in the selected register. The focal witness is rs2_data returning that word when rs2_addr selects the register. Port 1 stays on x0 so that a port 2 output wrongly driven by the port 1 address would read zero and fail. Reset and write commit are not counted as newly covered.
Public observations: rs2_data equals zero for the selected register after reset and before the write, as a support check; rs2_data equals all 32 bits of the written word when rs2_addr selects the written register and rs1_addr selects x0
Forbidden: Accessing internal signals, the register array or any hierarchy below the public ports; Checking only rs1_data, or repeating the port 1 write and read relation with different literals; Pointing both read ports at the written register during the focal observation, which would hide a port 2 address selection fault; Sweeping all registers, address pairs or data patterns; Adding further focal behaviors such as no-bypass, write isolation, reset priority, reset of loaded contents, retention or consecutive writes; Driving unresolved values on any input


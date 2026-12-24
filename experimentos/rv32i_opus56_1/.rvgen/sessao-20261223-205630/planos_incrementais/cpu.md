## Publica — incremento 1

Behavior: Outside reset, one rising edge of clk completes a non-control-transfer instruction and moves instr_addr from the current PC to pc + 4.
Coverage gap: T2 sequential execution: no test releases reset or applies a rising edge, so there is no public-port witness that a non-control-transfer instruction completes and advances the PC to pc + 4. The current suite only witnesses instr_addr being zero while rst is asserted.
Prerequisites: Asynchronous reset forces instr_addr to zero without a clock edge (witnessed by test_reset_drives_instr_addr_to_zero)
New factor: Sequential PC advance on a rising clock edge
Stimulus: Drive all inputs to known values and assert reset with the clock low. Present a legal no-operation instruction (an ADDI with x0 as both source and destination and a zero immediate), then release reset away from any rising edge. Let the design settle and apply a single rising edge while the same instruction is held.
Support/witness path: Support only: the already witnessed asynchronous reset establishes the known starting PC of zero. No support instruction or data-memory transaction is needed, because instr_addr exposes the focal behavior directly.
Public observations: instr_addr is still zero after reset is released and before the rising edge; instr_addr equals four after the single rising edge and a settling time
Forbidden: Accessing internal signals or hierarchy such as the pc, pc_plus4 or register file signals; Using branches, jumps, loads, stores or any instruction that writes a nonzero register; Claiming coverage of register write-back, ALU results, data-interface behavior, falling-edge insensitivity or PC wraparound; Deasserting reset coincident with a rising edge; Using reserved, illegal or malformed instruction encodings; Repeating the existing reset-only causal relation as the focal assertion

## Publica — incremento 2

Behavior: Outside reset, a legal store as the current instruction combinationally drives data_write to '1', while a non-store instruction at the same PC leaves it at '0'.
Coverage gap: Write qualification for the STORE class (T12/T8): no test shows that a legal store outside reset asserts data_write. The current suite only witnesses the reset value of instr_addr and the sequential advance to pc + 4, and never observes a data-interface output.
Prerequisites: Asynchronous reset forces instr_addr to zero (witnessed by test_reset_drives_instr_addr_to_zero).; Releasing reset with the clock low leaves the PC at the reset address, and a non-store instruction executes sequentially (witnessed by test_rising_edge_advances_pc_to_pc_plus_4).
New factor: Store instruction class asserting data_write
Stimulus: From the reset state, with reset released and the clock held low, present a legal ADDI with x0 as source and destination as the non-store baseline. Then replace only the instruction with a legal, aligned word store that uses x0 as both base and data register with a zero offset. No register needs to be initialized and no instruction needs to complete.
Support/witness path: No support sequence or witness transaction is needed: data_write is a public output that responds combinationally to instr_data. The ADDI baseline serves only as the contrast that attributes the change to the store class.
Public observations: data_write is '0' while the non-store instruction is presented outside reset.; data_write is '1' after the instruction is replaced by the word store and signals settle, with no rising edge applied.
Forbidden: Accessing internal signals or hierarchy such as mem_write, control_unit or reg_file.; Claiming coverage of register write-back, nonzero store data, address formation, width selection or byte and halfword stores.; Applying a rising edge, or testing PC advance or a memory commit as part of this case.; Testing the gating of data_write during reset in this case.; Using reserved, illegal, malformed or misaligned instructions.; Adding loads, branches, jumps or any second focal behavior.

## Publica — incremento 3

Behavior: While rst is asserted, data_write is 0 even when instr_data holds a legal store that requests a write outside reset.
Coverage gap: T1 Reset, data_write suppression: no test presents a store while rst is asserted. The suite witnesses the reset PC, the sequential PC + 4 advance, and data_write for a store versus a non-store outside reset only.
Prerequisites: Asserting rst forces instr_addr to zero without a clock edge (witnessed by test_reset_drives_instr_addr_to_zero).; Outside reset, a legal store drives data_write to 1 and a non-store leaves it at 0 (witnessed by test_store_asserts_data_write_outside_reset).
New factor: Suppression of data_write by asserted reset
Stimulus: With the clock held low throughout, present one legal word store that uses x0 as both base and data register, with a zero offset. Hold that instruction and the read data constant while the reset level alone changes: first asserted to initialize the state, then released, then asserted again. No instruction completes during the scenario.
Support/witness path: Support only: with reset released, the held store drives data_write to 1, which shows that the store request is active and that a later 0 is caused by reset. This repeats an existing witness and is not counted as new coverage. The focal witness is data_write going to 0 when reset is reasserted with the same store held and no clock edge.
Public observations: Support: data_write is 1 while the store is held and rst is 0.; Focal: data_write is 0 after settling while the same store is held and rst is 1, with no clock edge.
Forbidden: Accessing internal signals or hierarchy, including mem_write, control_unit or reg_file signals.; Applying any clock edge or changing the instruction between the released and reasserted reset observations.; Using reserved, illegal, unallocated or malformed instruction encodings.; Adding assertions about register clearing, store address, store data, access width or PC advance.; Claiming the support observation of data_write at 1 outside reset as new coverage.; Deasserting rst coincident with a rising clock edge.

## Publica — incremento 4

Behavior: Outside reset, the access size of the current store instruction determines data_width: a byte store drives the byte encoding and a word store drives the word encoding, without a clock edge.
Coverage gap: T8/T13 store width routing: no test observes data_width. The suite covers only the reset PC, the sequential PC + 4 step, data_write for a store versus a non-store, and reset suppression of data_write. This is the least complex missing behavior because it is combinational, needs no prior register state and routes a single control value. Register write-back, effective-address formation, loads, ALU operations, branches and jumps also remain without a public witness in this suite. They are more complex, and the remaining budget cannot cover them, so this case does not make coverage of the full strategy complete.
Prerequisites: Reset places instr_addr at zero (witnessed by test_reset_drives_instr_addr_to_zero); A legal store outside reset asserts data_write (witnessed by test_store_asserts_data_write_outside_reset)
New factor: Store access size selects data_width
Stimulus: After reset is released with the clock held low, present a legal word store of x0 at base x0 with zero offset. Then replace it with a legal byte store that has the same source register, base register and offset, so that only the access size differs.
Support/witness path: Support only: the reset release and store presentation already witnessed by the suite establish a valid store context. The focal behavior is directly observable on data_width, so no register preload, memory model or additional witness transaction is needed.
Public observations: data_width indicates word access while the word store is presented; data_width indicates byte access after only the store size changes, with no rising edge
Forbidden: Accessing internal signals or hierarchy, including control-unit outputs; Applying a rising clock edge between the two stores; Changing the source register, base register or offset between the two stores; Using nonzero register values, loads, branches, jumps or misaligned accesses; Asserting data_addr, data_write_data or memory contents as newly covered behavior; Counting data_write assertion or reset behavior as new coverage; Using reserved, illegal, unallocated or malformed instruction encodings; Enumerating every store size or offset


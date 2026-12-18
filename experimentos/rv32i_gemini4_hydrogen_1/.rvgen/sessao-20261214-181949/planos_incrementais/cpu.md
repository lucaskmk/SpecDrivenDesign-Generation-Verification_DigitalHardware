## Publica — incremento 1

Behavior: With reset inactive, executing non-branch and non-jump instructions advances instr_addr sequentially by four bytes per instruction cycle while keeping data_write deasserted.
Coverage gap: Sequential PC advance after reset release (Test strategy item 2: PC update control class)
Prerequisites: Asynchronous reset forcing instr_addr to zero
New factor: Sequential PC increment by four bytes on non-control-transfer instructions after reset release
Stimulus: A short linear sequence of register-neutral no-operation immediate instructions executing consecutively from the initial reset program address, terminating in a self-targeting halt jump instruction.
Support/witness path: Support: deassert reset after the proven reset state and terminate the linear instruction sequence with a self-targeting halt jump. Witness: observe instr_addr and data_write on the public ports across the linear instruction sequence.
Public observations: instr_addr advances sequentially by four bytes for each executed no-operation instruction; data_write remains inactive throughout the linear no-operation sequence
Forbidden: Reading or driving internal DUT hierarchy signals such as dut.pc, dut.next_pc, or dut.u_pc_reg; Testing register writeback data, ALU computation, data memory writes/reads, or conditional branches; Using illegal or unallocated instruction encodings

## Publica — incremento 2

Behavior: After reset, an ALU immediate instruction computes a non-zero value from the zero register and a signed immediate and updates the non-zero destination register without asserting data_write, while instr_addr advances sequentially.
Coverage gap: ALU immediate calculation and architectural register writeback to a non-zero destination register
Prerequisites: Asynchronous reset forcing instr_addr and data_write to zero, sequential instr_addr advance by four bytes per instruction, and halt loop stability.
New factor: Writeback of an ALU immediate result into a non-zero architectural register
Stimulus: After asynchronous reset, execute a single add-immediate instruction targeting a non-zero destination register from the zero register and a non-zero signed immediate, followed by a support store-word instruction reading that destination register as store data from zero base address, ending in a halt loop.
Support/witness path: Support witness path: a single store-word instruction placed immediately after the add-immediate instruction exposes the updated destination register on data_write_data with data_write asserted, followed by a halt loop; assertions verify only that data_write stays deasserted during the add-immediate instruction, instr_addr advances sequentially, and data_write_data equals the expected immediate value during the support store-word instruction.
Public observations: During the add-immediate instruction, data_write remains low and instr_addr advances sequentially to the support store-word instruction address. When the support store-word instruction executes, data_write is high and data_write_data matches the computed non-zero immediate value, after which instr_addr remains constant at the halt instruction address.
Forbidden: Do not inspect internal signals or sub-module hierarchies; do not combine multiple ALU operations, zero-register write-ignore checks, sub-word loads or stores, or conditional branches; do not claim the support store-word instruction as newly covered store-bus evidence.

## Publica — incremento 3

Behavior: Executing a word load instruction with base register zero and a positive word-aligned immediate offset drives the effective byte address on data_addr with word width and deasserted data_write, commits the 32-bit word presented on data_read_data into the non-zero destination register, and advances instr_addr sequentially.
Coverage gap: Word load transaction and load-data writeback routing from external data_read_data into a non-zero destination register
Prerequisites: Asynchronous reset forces instr_addr to zero and keeps data_write deasserted; Sequential instr_addr advance per instruction and halt self-loop stability; Commit of a 32-bit value to a non-zero destination register witnessed on data_write_data via a support store
New factor: Writeback routing of external data_read_data through the load path into a non-zero destination register
Stimulus: After reset release, execute a single word load instruction targeting a non-zero destination register from base register zero with a positive word-aligned immediate offset while driving a distinguishable non-zero 32-bit word on data_read_data, followed by a support store instruction reading that destination register and a terminating halt self-loop.
Support/witness path: Support sequence only: execute a store-word instruction with the loaded destination register as the store data source to expose its committed value on data_write_data, then enter a halt self-loop.
Public observations: During the word load instruction, data_write is deasserted, data_width selects word width, and data_addr equals the effective positive byte offset; After the word load commits, instr_addr advances by one instruction word; During the support store instruction, data_write_data matches the 32-bit word previously driven on data_read_data
Forbidden: Accessing internal hierarchy signals such as u_reg_file, u_load_unit, wb_data, or load_data; Combining sub-word loads, sign/zero extension, non-zero base register setup, or control-flow transfers in this case; Counting the support store instruction as newly covered store-bus semantics

## Publica — incremento 4

Behavior: When a conditional branch instruction evaluates its register predicate as true, the processor suppresses sequential PC+4 advance, keeps data_write deasserted, and updates instr_addr to pc plus the sign-extended B-type immediate offset.
Coverage gap: Taken conditional branch PC redirection (branch control-transfer class)
Prerequisites: Asynchronous reset forces instr_addr to zero and deasserts data_write; Sequential PC+4 advance on non-control-transfer instructions; ADDI writeback of a non-zero value into a non-zero architectural register; JAL self-loop halt stability at a target instruction address
New factor: taken conditional branch redirection of instr_addr using B-type immediate target calculation
Stimulus: Scenario class executing a support ADDI to establish a non-zero register operand, followed by a forward taken BNE comparing that non-zero register against the zero register to skip an intervening instruction, landing directly on a support halt loop.
Support/witness path: Support ADDI initializes the non-zero register operand using an already-proven path, and the taken branch outcome is witnessed directly on the external instr_addr port advancing to the branch target rather than the sequential address, followed by a support JAL halt loop.
Public observations: data_write remains deasserted during the conditional branch instruction; instr_addr updates directly from the branch instruction address to the forward B-type target address, skipping the intervening instruction address; instr_addr remains stable at the branch target address across the terminating halt loop while data_write stays deasserted
Forbidden: Do not inspect or assert internal signals such as branch_taken, is_branch, imm_b, or next_pc; Do not combine multiple branch opcodes or mix taken and untaken branch cases in this case; Do not use illegal, reserved, or unallocated instruction encodings


## Publica — incremento 6

Behavior: Evaluate a conditional branch instruction against general-purpose register operands: advance sequentially by four bytes when the branch condition is false, and jump to the current instruction address plus the signed B-type immediate offset when the branch condition is true, keeping data_write deasserted.
Coverage gap: Conditional branch next-PC selection (taken vs. untaken branch evaluation)
Prerequisites: Asynchronous reset to zero, sequential 32-bit PC advancement by four bytes, register-immediate arithmetic writeback, and halt-loop execution are already witnessed in the passing suite.
New factor: Conditional branch evaluation controlling next-PC selection
Stimulus: After reset release, establish two distinct non-zero general-purpose register operands via register-immediate arithmetic, execute a conditional branch instruction whose condition evaluates false so control falls through sequentially, modify an operand so the condition evaluates true, execute the conditional branch again to jump to a labeled non-sequential target, and terminate in an unconditional self-loop.
Support/witness path: Support register-immediate instructions establish the operand equality or inequality conditions prior to each branch, and the external instruction address and data write enable ports directly witness sequential fall-through, non-sequential branch target redirection, and write suppression.
Public observations: During the untaken branch cycle, data_write remains low and instr_addr advances by four bytes; during the taken branch cycle, data_write remains low and instr_addr updates to the labeled branch target instead of the sequential address.
Forbidden: Do not inspect internal signals such as branch_taken, branch_op, pc_plus_imm_b, or sub-component instances; do not use illegal or malformed instruction encodings; do not introduce 16-bit compressed instructions, CSR instructions, synchronous traps, or sub-word data memory accesses in this test.

## Publica — incremento 7

Behavior: When the fetched instruction is a 16-bit compressed instruction, the CPU decompresses and executes it, increments the PC register by 2 bytes to a halfword-aligned address, and continues fetching subsequent 32-bit instructions cleanly from that 2-byte boundary without asserting data_write.
Coverage gap: IALIGN=16 compressed instruction fetch and +2 sequential PC increment (Test strategy item 2)
Prerequisites: Asynchronous active-high reset initializes instr_addr to zero with data_write deasserted; Sequential 32-bit instruction fetch advances instr_addr by 4 bytes per instruction; Word store instruction exposes a general-purpose register value on data_write_data with data_write asserted
New factor: 16-bit compressed instruction decompression with +2 sequential PC advancement (IALIGN=16)
Stimulus: After releasing reset, execute a 16-bit compressed register-immediate instruction that initializes a compressible destination register to a non-zero value, immediately followed by a 32-bit support base-address setup instruction at the resulting halfword-aligned PC, a 32-bit support word store instruction to expose the compressed instruction result on the data bus, and a trailing unconditional self-loop.
Support/witness path: The 32-bit support base-address instruction at the halfword-aligned PC and the subsequent support word store forward the value produced by the compressed instruction onto data_write_data while data_write is asserted, confirming both decompression execution and valid instruction fetch across a 2-byte boundary.
Public observations: instr_addr advances by 2 bytes after the compressed instruction with data_write remaining deasserted; instr_addr advances by 4 bytes after the subsequent 32-bit support instruction fetched from the halfword-aligned address; data_write, data_width, data_addr, and data_write_data during the support store match the value written by the compressed instruction; instr_addr remains constant with data_write deasserted once the unconditional self-loop is reached
Forbidden: Do not read or assert internal signals such as is_compressed, instr_32, pc_reg, or seq_pc; Do not combine CSR instructions, traps, or branches into this test case; Do not use illegal or unallocated encodings not accepted by assemble_rv32imcb_zicond_zicsr; Do not calculate raw binary or hex instruction words manually instead of using assemble_rv32imcb_zicond_zicsr

## Publica — incremento 8

Behavior: Execute Zicsr CSRRW instructions so cpu drives csr_unit read/write controls, updates a writable M-mode CSR, and routes csr_rdata through the wb_sel writeback multiplexer into rd while keeping data_write deasserted.
Coverage gap: Zicsr CSR read/write execution and wb_sel CSR writeback path (strategy item 4)
Prerequisites: Asynchronous active-high reset of instr_addr and data_write; Sequential PC increment by four bytes on 32-bit instructions; General-purpose register setup using ALU immediate instructions; Word store transaction exposing a general-purpose register on data_write_data
New factor: Zicsr CSRRW writeback routing from csr_unit into rd
Stimulus: After reset release, support arithmetic instructions initialize two distinct non-zero operand registers and a word-aligned base address register. A CSRRW instruction targeting x0 writes the first operand into mscratch, and a second CSRRW instruction writes the second operand into mscratch while reading the prior CSR value into a non-zero destination register. A support word store then writes that destination register to memory before entering an unconditional self-loop.
Support/witness path: Support ALU immediate instructions establish the non-zero CSR payloads and aligned RAM base address; a trailing support word store exposes the CSR value captured in rd on data_write_data.
Public observations: instr_addr advances sequentially by four bytes across each setup, CSRRW, and support store instruction and holds steady in the self-loop; data_write remains deasserted during reset, setup, CSRRW, and halt-loop cycles; During the witness store cycle, data_write is asserted, data_width indicates word width, data_addr equals the base address, and data_write_data equals the first operand written to and read back from mscratch
Forbidden: Accessing internal hierarchical signals such as dut.csr_rdata, dut.wb_sel, or dut.u_csr_unit; Testing trap entry, MRET, or illegal CSR exceptions in this case; Manually assembling instruction words or hardcoding hex machine-code literals instead of using the assembler

## Publica — incremento 9

Behavior: Executing ECALL at a non-zero PC redirects execution to the configured word-aligned mtvec trap handler address instead of advancing sequentially, while keeping data_write deasserted.
Coverage gap: Synchronous ECALL trap entry redirecting the program counter to mtvec with data_write deasserted
Prerequisites: Asynchronous reset of instr_addr to zero and data_write deassertion (test_cpu_async_reset_pc); Sequential 4-byte PC advancement and ADDI execution (test_cpu_sequential_pc_after_reset); CSRRW write to a writable M-mode CSR (test_cpu_zicsr_csrrw_writeback); Unconditional self-loop halt via JAL (test_cpu_jal_control_transfer_and_link)
New factor: Synchronous ECALL trap redirection of the PC to mtvec
Stimulus: From reset, a minimal program uses support setup instructions to write a distinct word-aligned trap-handler address into the machine trap-vector base register, then executes a single environment call instruction at a non-zero program counter while the trap-handler address holds an unconditional self-loop and the sequential fall-through location holds a distinct non-store instruction.
Support/witness path: Support: integer immediate and CSRRW instructions configure mtvec with the trap-handler address prior to ECALL, and a JAL self-loop at the trap-handler address stabilizes the post-trap PC; the focal ECALL trap redirection is directly witnessed via the public instr_addr and data_write ports.
Public observations: instr_addr steps sequentially through the support setup instructions to the ECALL address.; During the ECALL cycle, data_write remains low.; Immediately following ECALL, instr_addr jumps directly to the configured mtvec handler address rather than the sequential fall-through address.; instr_addr holds at the trap-handler self-loop with data_write remaining low.
Forbidden: Accessing internal hierarchy signals such as trap_enter, mtvec_out, mepc_out, or u_csr_unit; Testing MRET trap return in the same case; Testing nonzero mtvec mode bits or alignment masking in the same case; Testing illegal instructions, EBREAK, or misaligned load/store traps in the same case; Testing unallocated, reserved, or malformed instruction encodings


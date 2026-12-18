## Publica — incremento 1

Behavior: With reset deasserted, executing sequential non-branch, non-jump register-immediate instructions advances the instruction address output by four bytes per instruction evaluation while keeping data write disabled.
Coverage gap: Sequential instruction address progression after reset deassertion
Prerequisites: Asynchronous active-high reset initializes the instruction address output to zero
New factor: Sequential instruction address advancement by four bytes upon reset deassertion
Stimulus: Release reset from the zero-initialized state and supply a short sequence of non-branching register-immediate instructions (such as add-immediate operations) from instruction memory.
Support/witness path: Direct public port observation on the instruction address and data write ports; no support instruction sequence is needed because sequential fetch progression is directly exposed on the instruction address port.
Public observations: Instruction address advances by four bytes per instruction evaluation starting from zero; Data write enable remains inactive throughout non-store execution
Forbidden: Do not test jumps, branches, loads, stores, or halt loops in this case; Do not observe internal CPU signals or register file state; Do not use unrecognized or illegal instruction encodings

## Publica — incremento 2

Behavior: Executing a word store (SW) drives data_write active, sets data_width to word width, computes data_addr as rs1 plus the signed S-type immediate, places rs2 unmodified on data_write_data, and advances instr_addr sequentially by four bytes.
Coverage gap: Store word (SW) public data-bus write transaction and effective address/data forwarding (Test strategy section 5)
Prerequisites: Asynchronous active-high reset clears instr_addr to zero and keeps data_write inactive.; Sequential instruction execution after reset release advances instr_addr by four bytes per instruction with data_write inactive on non-store instructions.
New factor: Word store (SW) public data-bus write signaling
Stimulus: Support: after reset deassertion, execute sequential register-immediate arithmetic instructions to populate two distinct general-purpose registers with non-zero base-address and payload values. Focal: execute a word-store instruction using that base register, a non-zero signed offset, and that payload register, followed by a trailing non-store instruction.
Support/witness path: The support register-immediate instructions establish known non-zero values in rs1 and rs2 prior to the store cycle so the store's computed effective address and source operand become directly observable on data_addr and data_write_data.
Public observations: During the store instruction cycle, data_write is active high, data_width selects word access, data_addr equals the sum of the initialized base register and signed offset, and data_write_data equals the unmodified payload register.; After the store instruction commits, instr_addr advances sequentially by four bytes and data_write returns low on the subsequent non-store instruction.
Forbidden: Do not inspect or assert internal CPU signals or submodule hierarchy.; Do not combine byte/halfword stores, loads, branches, jumps, or reset-suppression checks into this case.; Do not assert the arithmetic values produced by the support sequence independently of the store data-bus outputs.

## Publica — incremento 3

Behavior: Executing a word load instruction computes the effective byte address from rs1 plus the signed I-immediate, presents a non-writing word-sized read on the external data bus, and writes the 32-bit value from data_read_data into rd on completion.
Coverage gap: Load-word (LW) read path from data_read_data through writeback to a general-purpose register
Prerequisites: Asynchronous reset clearing PC and registers to zero; Sequential PC+4 progression with immediate arithmetic register setup; Store-word (SW) transaction verifying data_addr, data_width, data_write, and data_write_data
New factor: Word load writeback from data_read_data into a general-purpose register
Stimulus: Following reset release, use support immediate arithmetic to set a non-zero base address in a source register, execute a word load with a non-zero signed offset into a distinct destination register while supplying a distinct non-zero word on the external data read bus, and execute a trailing support word store of that destination register.
Support/witness path: Support immediate arithmetic establishes the base register, and a trailing support word store copies the loaded destination register onto data_write_data so the register update is observable through public ports.
Public observations: During the word load instruction, data_write is deasserted, data_width indicates word access, and data_addr matches the base register plus signed offset.; After the word load completes, sequential PC advances by four and the trailing support word store drives data_write_data with the exact non-zero word provided on data_read_data.
Forbidden: Accessing internal signals or submodules such as u_reg_file, u_lsu, wb_sel, or load_data; Mixing sub-word load widths, sign extension, or non-sequential jumps/branches into this case; Supplying zero on data_read_data where it cannot be distinguished from the post-reset register value

## Publica — incremento 4

Behavior: Executing a JAL instruction at a non-zero PC updates instr_addr to pc + imm_j on the next cycle while suppressing data_write and writing pc + 4 to rd
Coverage gap: Next-PC jump selection and PC-plus-4 link writeback for JAL (none of the control-transfer classes JAL, JALR, or BRANCH have any public-port witness yet)
Prerequisites: Asynchronous reset clears instr_addr to zero and deasserts data_write; Sequential PC advancement by four bytes after reset release; SW data bus transaction exposes a general-purpose register value on data_write_data
New factor: JAL control transfer execution
Stimulus: After reset release, execute a short setup sequence that initializes a base-address register to advance the PC to a non-zero address, then execute a JAL instruction targeting a distinct forward offset with a non-zero link register, followed at the target address by a store of that link register and a halt loop.
Support/witness path: Support: a single register-immediate addition establishes a non-zero base address and advances the PC away from zero before JAL. Focal observation: during JAL, data_write remains deasserted and instr_addr transitions directly to the computed jump target rather than sequential PC plus four. Public witness: at the jump target, a store word instruction writes the link register to data_write_data at the base address so the saved return address is observed on public ports.
Public observations: instr_addr transitions from the JAL address directly to the non-sequential jump target; data_write remains deasserted during the JAL cycle; data_write, data_width, data_addr, and data_write_data during the target store instruction witness the saved PC-plus-4 link value in rd
Forbidden: Do not access internal hierarchy signals such as next_pc, is_jal, wb_sel, or reg_file contents; Do not combine JALR, conditional branches, sub-word loads/stores, or x0 immutability checks into this case; Do not omit the support store witness or use zero as the JAL PC where link value and reset value cannot be distinguished


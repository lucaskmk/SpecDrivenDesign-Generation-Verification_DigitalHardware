## Publica — incremento 6

Behavior: A 16-bit compressed instruction presented at the reset vector commits the program counter to previous fetch address plus two, observed on instr_addr.
Coverage gap: TS-3 compressed sequential successor: the 16-bit instruction length path (pc+2) has no public-port witness; only the 32-bit pc+4 path is witnessed.
Prerequisites: Asynchronous reset forcing instr_addr to 0x00000000 (witnessed); 32-bit sequential successor advancing instr_addr by 4 (witnessed).
New factor: instruction length
Stimulus: A 16-bit compressed instruction presented at the reset vector after asynchronous reset deassertion.
Support/witness path: The asynchronous reset sequence (rst asserted, instr_addr forced to 0x00000000, data_write = 0) is the support starting state; it is already witnessed and not counted as new coverage.
Public observations: instr_addr equals the previous fetch address plus two; instr_addr(0) remains '0'.
Forbidden: Do not inspect internal selectors (is_compr, pc_src, next_pc); do not require register readback or prior architectural state beyond reset; do not treat the support reset sequence as newly covered.

## Publica — incremento 7

Behavior: A FENCE-family word is accepted as an architectural NOP: it does not trap, commits no register or memory side effect, and the program counter advances by four bytes.
Coverage gap: TS-18: the FENCE/NOP instruction family (opcode 0001111, funct3 000) has no public-port witness that it executes as an architectural NOP without trapping, including with non-zero hint fields.
Prerequisites: Asynchronous reset forcing instr_addr to 0x00000000 and data_write to 0 (witnessed by the passing suite); a 32-bit sequential-successor instruction advancing instr_addr by four (witnessed by the passing suite).
New factor: FENCE opcode family decode acceptance as a non-trapping architectural NOP.
Stimulus: Present a FENCE word with non-zero hint fields (non-zero fm, pred, succ, rs1, or rd) at the reset vector after asynchronous reset deassertion, so that a decoder incorrectly gating FENCE on zero fields would trap; allow one program-counter commit.
Support/witness path: Assert asynchronous reset and observe instr_addr = 0x00000000 and data_write = 0 (already witnessed); deassert reset; the FENCE word is fetched at the reset vector.
Public observations: After the rising edge, instr_addr equals the previous fetch address plus four; during the FENCE cycle data_write remains 0.
Forbidden: Do not inspect internal selectors (illegal, sys_op, trap, pc_src, mem_write); do not require register readback or prior architectural state; do not use FENCE.I (funct3 001) or any reserved/illegal encoding.

## Publica — incremento 8

Behavior: A taken conditional branch redirects the program counter to the branch target (current PC plus the branch offset) at the committing edge, observed on instr_addr; the branch is not a store, so the public data_write remains 0 during its cycle.
Coverage gap: TS-4 conditional-branch control class has no public-port witness: no branch instruction has been executed, so the taken-branch PC redirection to the branch target and its distinction from the sequential successor are unobserved.
Prerequisites: Asynchronous reset forcing instr_addr to 0x00000000 and data_write to 0 (witnessed by the passing reset tests); deassertion of reset and one program-counter commit (witnessed by the sequential-successor tests). No prior architectural state is required because both branch source operands read the reset value zero.
New factor: Conditional branch taken (the branch control class and its taken-branch PC redirection).
Stimulus: A taken conditional branch instruction placed at the reset vector with a distinct nonzero branch offset, executed after asynchronous reset deassertion, with both branch source operands reading the reset value zero.
Support/witness path: Asynchronous reset is asserted (instr_addr forced to 0x00000000, data_write 0 — already witnessed); reset is deasserted; the branch word is presented at the reset vector; one program-counter commit occurs.
Public observations: After the commit, instr_addr equals the branch target (reset vector plus the branch offset), distinct from the sequential successor (reset vector plus 4); during the branch cycle data_write = 0.
Forbidden: Do not inspect internal selectors (pc_src, branch_taken, mem_write, reg_write, wb_sel, trap, is_compr); do not require register readback or prior architectural state beyond reset; do not treat data_width or data_write_data as constrained for a branch; do not select reserved, illegal, unallocated, or malformed encodings.

## Publica — incremento 9

Behavior: A legal load instruction presents its effective address, rs1 + I, on the public data_addr bus combinationally inside its own cycle, with no program-counter commit required. The base register reads its reset value zero, so the observed address equals the load's immediate operand exactly: the full 32-bit effective address, with the low bits neither masked nor truncated.
Coverage gap: TS-12 load class. No load instruction has any public-port witness in the accumulated suite, and the effective address of a load (rs1 + immediate) has never been observed on the public data_addr port. The only memory-bus evidence so far belongs to the store class (data_width encoding and data_write = 1); data_addr carries zero assertions across every passing case, so the load address path, the immediate-I routing into it and the unmasked low bits are entirely unwitnessed.
Prerequisites: Asynchronous reset forcing instr_addr to the reset vector and data_write to 0 (witnessed by the passing reset cases); reset deassertion leaving the fetch address at the reset vector with the combinational datapath live (witnessed by the sequential-successor and FENCE cases); presentation of a word at the reset vector and observation of a public bus output within that same cycle (witnessed by the store-width case). No register write, no prior architectural state, no CSR state and no clock edge are required.
New factor: load-class effective-address routing onto the public data_addr port
Stimulus: A single legal word-aligned load instruction placed at the reset vector after asynchronous reset deassertion, with the base register reading its reset value zero and a nonzero word-aligned immediate operand, so the effective address is determined solely by that immediate. The instruction is observed within its own cycle; the scenario contains no program-counter commit, no second instruction and no prior architectural state.
Support/witness path: Asynchronous reset assertion and deassertion at the reset vector, then presentation of the load word at the reset vector and settling of the combinational datapath inside the load's own cycle. Every step of this path is already witnessed by the passing reset, sequential-successor and store-width cases and is not counted as newly covered behavior.
Public observations: data_addr equals the load's immediate operand, because the base register contributes its reset value zero; the value is the exact 32-bit effective address with no low-bit masking and no truncation.; Guard, not a second focal behavior: data_write stays 0 during the load cycle, confirming the presented word is treated as a load rather than a store. This guard is not counted as new coverage of the load-exclusivity claim.
Forbidden: Do not inspect any internal signal or child output (data_addr source, load_sel, mem_width, wb_sel, alu_src, imm_sel, trap, is_compr, csr_addr or any regfile/ALU/load_store node); only the declared public ports may be observed.; Do not assert anything about data_width or data_write_data for a load: the contract leaves them unconstrained outside store instructions.; Do not require a register readback, a CSR read, a clock edge, a program-counter commit, a memory commit or any prior architectural state.; Do not use a misaligned load offset, a reserved or illegal encoding, or any instruction word that is not legal source accepted by the profile assembler.; Do not count the reset support path, the fetch presentation or the data_write guard as newly covered evidence, and do not report any observation as a measurement of an internal selector.


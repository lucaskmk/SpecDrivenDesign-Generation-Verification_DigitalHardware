## Publica — incremento 1

Behavior: Asynchronous reset suppresses the data-store issue signal.
Coverage gap: Reset edge case: while asynchronous active-high rst is asserted, the CPU must not issue a store, so data_write must be '0'; the current suite witnesses only that rst forces instr_addr to zero.
Prerequisites: The passing test reset_forces_instr_addr_to_zero already establishes a concrete public-port witness that rst='1' is applied and forces instr_addr to zero before any clock edge; no post-reset execution, register readback, or instruction semantics are required.
New factor: data_write reset level
Stimulus: Hold rst high with arbitrary instruction and read-data inputs present, and observe the data transaction outputs before any rising edge of clk.
Support/witness path: Direct public-port observation during reset; no support instructions or witness transactions are needed.
Public observations: While rst='1', data_write is '0'; instr_addr remains zero as already witnessed.
Forbidden: Do not inspect internal signals such as pc, regfile, control, or mem_if; do not assert register contents, post-reset execution, PC increment, or any instruction semantics; do not use reserved, illegal, unallocated, or malformed instruction encodings; do not count the already witnessed PC-zero reset fact as new evidence.

## Publica — incremento 2

Behavior: After reset is released, one legal RV32I non-branch, non-store instruction resident at PC 0 commits and the public instr_addr changes from PC 0 to PC + 4.
Coverage gap: Post-reset sequential next-PC behavior: the first committed non-branch instruction at PC 0 must advance the exposed PC by one word (normative T3 minimal instance; also the post-release first-execution part of T1).
Prerequisites: Already passing public-port witnesses: asynchronous reset forces instr_addr to 0x00000000 while rst is high, and reset suppresses data_write. Those reset facts are support only and are not re-counted.
New factor: post-reset sequential PC increment (pc+4) only
Stimulus: Scenario class: assert reset, then release it with a single legal RV32I immediate-ALU instruction whose destination is not x0 placed at PC 0; no branch, jump, load, or store is used, and no data-memory transaction is focal.
Support/witness path: Use the already witnessed reset-to-PC-0 condition as support; after reset release, sample instr_addr while the PC is still 0, allow one instruction to commit, then sample instr_addr again. No register-file or RAM witness transaction is needed.
Public observations: Before the commit, instr_addr = 0x00000000; after the commit, instr_addr = 0x00000004. Only instr_addr is asserted for this case.
Forbidden: Do not observe or drive internal signals such as pc, next_pc, regfile, ALU, or control state; do not use branch/jump/load/store instructions; do not assert register values, data_write, data_addr, or RAM contents; do not use reserved or illegal encodings; do not count the reset assertions as newly covered.

## Publica — incremento 2

Behavior: Reset recovery: on rst deassertion, instr_addr still equals the reset PC before the next clock commit; after that commit, instr_addr equals the reset PC plus one instruction word, proving the first post-reset instruction was fetched from PC 0 and the pc+4 next-PC path was selected.
Coverage gap: T1 reset-release edge: after asynchronous reset is deasserted, the public PC port must remain at the reset PC until the first post-release clock commit, and that first commit must execute the instruction at PC 0.
Prerequisites: Already witnessed by the passing suite: while rst is high, instr_addr is forced to the reset PC and data_write is low even when a legal store word is present on instr_data.
New factor: rst deassertion edge only
Stimulus: Scenario class: hold reset asserted with a legal non-branch RV32I instruction visible at the reset PC, then release reset while that same instruction remains visible; observe only the public PC port before and after the first post-release clock commit.
Support/witness path: The already-covered reset assertion is support. The single legal instruction at the reset PC is only ROM content needed to make the first post-reset commit observable through instr_addr; no data-memory transaction or register readback is used.
Public observations: Before the first post-release clock commit, instr_addr equals the reset PC. After that commit, instr_addr equals the reset PC plus one instruction word, so execution resumed from PC 0 with the sequential next-PC path.
Forbidden: Do not inspect internal signals such as pc, next_pc, regfile, control, alu, or mem_if. Do not use reserved, illegal, unallocated, or malformed encodings. Do not assert data_write, data_width, data_write_data, data_read_data, register contents, loads, stores, branches, jumps, halt, or x0 semantics in this case. Do not count the reset assertion or the single PC advance as new coverage of T2 through T22.

## Publica — incremento 3

Behavior: A legal non-store RV32I instruction outside reset does not issue a data-memory write.
Coverage gap: Normal-operation deassertion of data_write for a non-store instruction (representative of T18): the passing suite witnesses data_write='0' only while rst='1', not for a non-store instruction in a normal rst='0' cycle.
Prerequisites: Asynchronous reset forces instr_addr to the reset PC before any clock edge (already witnessed).; Reset suppresses data_write even when the instruction input is a store (already witnessed).; After mid-cycle reset release, the reset PC is held until the first post-release rising edge and that edge advances the PC by one instruction word (already witnessed).
New factor: data_write deassertion for a non-store instruction outside reset
Stimulus: Scenario class only: after asynchronous reset and mid-cycle release, place one legal non-store, non-branch RV32I instruction at the reset PC and observe the data-memory write control during that first normal cycle before the committing clock edge; no store, branch, jump, load, register-value, or memory-commit behavior is the focal claim.
Support/witness path: Use the already-witnessed reset, reset-release, and first-post-release-edge sequence only as support to establish a normal rst='0' cycle at the reset PC; the focal public witness is the data_write port in that cycle. The support reset/PC behavior is not counted as newly covered.
Public observations: With rst driven to '0' and a legal non-store instruction visible on instr_data, data_write is '0' during the cycle before the first post-release rising edge.
Forbidden: Do not use internal signals, hierarchy, or implementation internals.; Do not assert architectural register values or virtual RAM contents.; Do not use reserved, illegal, unallocated, or malformed instruction encodings; the stimulus must be legal assemble_rv32i source.; Do not enumerate all non-store classes or treat the reset-suppressed data_write fact as new evidence.; Do not calculate instruction words, binary encodings, hex literals, Python, Cocotb code, clock-edge counts, or test steps in the stimulus.; Do not exceed the available incremental budget.

## Publica — incremento 4

Behavior: JAL x0, 0 keeps the architectural PC fixed across rising edges, so instr_addr remains the reset PC instead of advancing.
Coverage gap: Control-flow halt/jump-target class: no public-port witness that JAL can select a next PC other than pc+4, specifically the legal halt loop JAL x0, 0 (strategy T4 and the JAL arm of T20).
Prerequisites: Already passing public witnesses establish asynchronous reset forcing instr_addr to the reset PC, reset release holding that PC until the first post-release edge, and one post-release edge committing an instruction from the reset PC; no register-file, ALU, load, or store behavior is required as a prerequisite.
New factor: JAL zero-offset next-PC selection (halt loop)
Stimulus: After asynchronous reset release, execute the legal halt instruction JAL x0, 0 at the reset PC for several cycles; no data-memory transaction is needed.
Support/witness path: Use only the already-passing reset and reset-release path to place the PC at the reset value; the focal fact is directly observable on instr_addr, so no store or register-readback support transaction is needed.
Public observations: instr_addr equals the reset PC (zero) before the first post-release edge and remains the reset PC (zero) after each subsequent rising edge, showing the JAL target did not advance the PC.
Forbidden: Do not observe dut.pc, dut.next_pc, regfile, ALU, or control internals; do not use reserved, illegal, unallocated, or malformed encodings; do not enumerate JAL offsets or combine JAL with JALR/branch in the same case; do not add a store/load witness as a new covered behavior; do not assert data_write or register values as the focal fact; do not put binary encodings, instruction words, hex literals, Python, Cocotb code, clock-edge counts, or test steps in the stimulus.


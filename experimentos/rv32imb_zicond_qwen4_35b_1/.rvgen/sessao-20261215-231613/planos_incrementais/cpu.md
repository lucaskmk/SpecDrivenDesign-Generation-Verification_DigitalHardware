## Publica — incremento 1

Behavior: While asynchronous reset is asserted and no clock edge is applied, the public write control reads '0' even though the instruction word presented at the reset vector is a legal store instruction.
Coverage gap: TS-1 reset-qualification sub-case: the public data_write must read '0' for a store word placed at the reset vector while rst is asserted, which is the only observable witness of the AND (NOT rst) qualification term of the public write control.
Prerequisites: Asynchronous reset forcing is already witnessed by the current passing suite: with rst asserted and the clock held idle, instr_addr reads the reset vector with no edge required.
New factor: reset qualification of the public write control
Stimulus: A scenario class in which a legal store instruction word is presented at the reset vector while asynchronous reset is asserted; the public write control port is observed during the reset interval.
Support/witness path: Reuse the already-witnessed reset stimulus (assert rst, hold the clock idle, present the word at the reset vector) as support; the only change is that the word at the reset vector is a store. The focal witness transaction is the observation of the public write control during reset; the reset-forced instr_addr is support only and is not counted as new coverage.
Public observations: data_write reads '0' throughout the reset interval; instr_addr reads the reset vector as the support witness.
Forbidden: Do not cite internal selectors (load_store.data_write, ctrl.mem_write, the reset gating, or any private code) as evidence; do not require a clock edge or a reset-release sequence; do not assert on data_addr, data_width, or data_write_data during reset because the contract leaves them unconstrained; do not count the already-witnessed reset forcing of instr_addr as newly covered; do not extend this case to undecodable store-opcode words, which is a separate TS-14 factor.

## Publica — incremento 2

Behavior: After asynchronous reset is deasserted, a sequential-successor instruction (any legal instruction that is neither a taken branch nor an unconditional jump) causes the fetch address to advance by four bytes, observed through instr_addr.
Coverage gap: TS-3 — Sequential successor: no public-port witness that the program counter advances by four bytes for a sequential-successor instruction after asynchronous reset is deasserted.
Prerequisites: TS-1 reset forcing (instr_addr = 0x00000000 and data_write = 0 during rst = '1', including the store-at-reset-vector qualification sub-case) is witnessed by the passing suite.
New factor: the sequential-successor next-PC rule
Stimulus: A scenario class in which the reset vector holds a sequential-successor instruction, reset is deasserted, and the program counter commits its successor value so that the fetch address is observed after the commit.
Support/witness path: The TS-1 reset sequence (rst asserted, instr_addr = 0x00000000) establishes the starting state; deassertion of rst and the first program-counter commit are the support for observing the successor rule. The support behavior (reset forcing) is not counted as newly covered.
Public observations: instr_addr equals the previous fetch address plus four after the successor commit; data_write remains 0 for a non-store instruction.
Forbidden: Do not observe internal signals (pc, next_pc, reg_write, wb_sel, alu_src, imm_sel, pc_src, branch_taken, mem_write, mem_width, load_sel); do not require a specific instruction encoding or hex literal; do not test branches, jumps, loads, stores, or M/Zba/Zbb/Zbs/Zicond operations in this case.

## Publica — incremento 3

Behavior: The halt-loop instruction commits a next program counter equal to the current program counter, leaving the fetch address unchanged on consecutive rising edges after reset deassertion.
Coverage gap: TS-6 halt loop: an unconditional jump whose target is the current fetch address (jal x0, 0) must commit next_pc = pc, so instr_addr stays constant across successive program-counter commits. No existing witness exercises any unconditional-jump control class or the next_pc = pc relation.
Prerequisites: Asynchronous reset forcing the fetch address to zero (TS-1, witnessed by test_async_reset_forces_instr_addr_zero); sequential-successor fetch advance observed on instr_addr after a program-counter commit (TS-3, witnessed by test_sequential_successor_advances_fetch_by_four). Both prerequisites are already passing public-port witnesses.
New factor: Halt loop — an unconditional jump with zero offset and zero destination register, so the committed next program counter equals the current program counter instead of advancing by four.
Stimulus: Halt-loop scenario class: the reset vector word is an unconditional jump whose target is the fetch address itself, so after reset deassertion the program counter never advances and the fetch address is observed across successive program-counter commits.
Support/witness path: Asynchronous reset assertion and deassertion (already witnessed, not counted as new coverage); presentation of the halt-loop word at the reset vector; successive program-counter commits observed on instr_addr.
Public observations: instr_addr remains constant at the reset vector across successive program-counter commits after reset deassertion.
Forbidden: Do not observe or cite internal selectors (pc_src, branch_taken, reg_write, wb_sel); do not require a nonzero jump target; do not combine with other control classes such as branches, JALR, loads, or stores; do not treat the reset support sequence as newly covered behavior.

## Publica — incremento 4

Behavior: A legal store instruction selects the public data_width encoding from its funct3 field: SB produces the byte encoding, SH the halfword encoding, and SW the word encoding.
Coverage gap: TS-13 store class: no legal store instruction has been witnessed on the public bus. The accumulated suite has only observed data_write = 0 and has never exercised the data_width encoding or the store write-control assertion.
Prerequisites: Asynchronous reset deassertion and fetch of the instruction at the reset vector, both already witnessed by the passing TS-1 and TS-3 cases.
New factor: store width encoding
Stimulus: A legal store instruction (SB, SH, or SW) presented at the reset vector following asynchronous reset deassertion, with the public data_width observed during its cycle.
Support/witness path: Asynchronous reset deassertion from the reset vector (already witnessed by the passing suite; not counted as new coverage).
Public observations: data_width equals the byte encoding for SB, the halfword encoding for SH, and the word encoding for SW; the three encodings are pairwise distinct.
Forbidden: Do not observe or assert internal signals such as mem_width, load_sel, or ctrl outputs; do not require register readback or prior architectural state; do not treat data_width as constrained for non-store instructions.


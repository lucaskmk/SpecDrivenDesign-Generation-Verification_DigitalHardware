## Publica — incremento 1

Behavior: When asynchronous reset is released, the CPU begins sequential instruction fetch from the reset address, advancing the instruction address output by four bytes for each non-branching instruction while keeping the data memory write-enable output deasserted.
Coverage gap: Sequential PC progression after reset deassertion
Prerequisites: Asynchronous active-high reset clears the instruction address output to the base reset address (witnessed by test_cpu_async_reset_instr_addr).
New factor: Sequential PC advancement upon reset release
Stimulus: Hold reset active initially, then release reset and supply a short stream of consecutive non-branching register-immediate arithmetic instructions via the external instruction port with data memory read input idle.
Support/witness path: Direct observation of the external instruction address output and data write-enable output across consecutive fetch cycles.
Public observations: The instruction address output advances by four bytes per instruction along the sequential fetch stream, and the data write-enable output stays inactive on every cycle.
Forbidden: Do not access internal pipeline signals or registers; do not introduce branches, jumps, loads, stores, stalls, or division instructions; do not assert intermediate register contents.

## Publica — incremento 2

Behavior: A word store instruction advances sequentially through the pipeline into the MEM stage and drives active data_write for that single MEM cycle along with word data_width, effective byte address on data_addr, and the source register value on data_write_data, returning data_write to inactive afterward.
Coverage gap: Registered MEM-stage word store transaction on the external data bus
Prerequisites: Asynchronous active-high reset initializes instr_addr and suppresses data_write; Sequential four-byte instr_addr progression after reset release
New factor: Registered word store transaction on the external data memory bus in the MEM stage
Stimulus: After releasing reset, execute a short hazard-free sequential program that initializes distinct non-zero base and data registers using immediate arithmetic instructions separated by NOP padding so each register commits before being read, followed by a word store with a non-zero positive offset and trailing NOP instructions.
Support/witness path: Support: reset release and NOP-spaced immediate arithmetic instructions establish non-zero base and source register contents via normal writeback without exercising forwarding or stalls. Witness: the word store reaches the MEM stage and exposes the computed target address, word width, active write enable, and stored data value directly on the public data bus ports.
Public observations: data_write remains inactive while support immediate instructions and NOPs advance prior to the store entering MEM; During the store MEM cycle, data_write is active, data_width selects word width, data_addr equals the computed base plus immediate offset, and data_write_data equals the stored register value; After the store exits MEM into trailing NOPs, data_write returns inactive; instr_addr continues advancing sequentially by four bytes per cycle without stalling or redirecting
Forbidden: Do not inspect or assert internal pipeline registers, forwarding signals, or register-file storage; Do not omit NOP spacing between register initialization and the store so that EX forwarding or WB-to-ID bypass is untested here; Do not combine branches, jumps, loads, or division operations in this case

## Publica — incremento 3

Behavior: A hazard-free LW instruction computes the effective byte address in EX, drives data_addr with word width and inactive data_write during MEM, captures the word presented on data_read_data through the load-store unit, and commits it to the destination register in WB.
Coverage gap: Hazard-free word load (LW) transaction reading from data_read_data in MEM and committing writeback to a non-zero general-purpose register.
Prerequisites: Asynchronous active-high reset and sequential instruction address progression; Hazard-free ADDI register setup and registered SW data bus transaction
New factor: Word load capture from data_read_data into a non-zero destination register
Stimulus: Support sequence initializes a non-zero base register to a word-aligned address using an immediate addition separated by NOPs; the focal LW instruction reads a distinct non-zero word supplied on the external data read bus into a non-zero destination register; after NOP separation to avoid hazards, a trailing support SW instruction writes that destination register out to a separate word-aligned address.
Support/witness path: Support immediate addition establishes the base address, NOP padding isolates the load from any forwarding or load-use stall, and a trailing support SW exposes the loaded register value on the external write data bus.
Public observations: During the LW memory stage, data_write remains deasserted, data_width indicates a word transfer, and data_addr matches the effective word-aligned load address.; During the trailing support SW memory stage, data_write asserts and data_write_data equals the exact non-zero word supplied on data_read_data during the LW memory stage.; Instruction address progression remains strictly sequential without pipeline stalls.
Forbidden: Do not inspect or assert internal pipeline registers, reg_file contents, forwarding selectors, or lsu signals.; Do not place the dependent SW adjacent to LW or introduce load-use stalls or data forwarding.; Do not target x0 as the LW destination register.

## Publica — incremento 3

Behavior: A hazard-free LW instruction in a sequential instruction stream reads a non-zero 32-bit word from data_read_data during its MEM stage, routes it through MEM/WB writeback into the destination register, and preserves it without asserting data_write during the load.
Coverage gap: Hazard-free word load (LW) transaction reading external data_read_data through MEM/WB into a general-purpose register
Prerequisites: Asynchronous reset, sequential PC progression (lote-001-caso-01), and hazard-free register writeback observed via a word store bus transaction (lote-002-caso-01) already have passing witnesses.
New factor: Word load (LW) reading external data_read_data into a general-purpose register
Stimulus: Sequential instruction stream with no-operation padding between dependent instructions: initialize a non-zero base address register, execute a word load targeting that base address while external memory supplies a distinct non-zero word on data_read_data, wait with no-operation padding until writeback completes, and issue a trailing word store of the loaded register to another offset.
Support/witness path: Support sequence: base-address initialization, no-operation hazard-avoidance padding, and the trailing word store are support only to set up the load address and expose the loaded register value on the public data bus; they are not counted as newly covered.
Public observations: Assert that sequential instruction fetching continues uninterrupted, that during the load transaction data_write stays inactive while data_addr and word-sized data_width reflect the load access, and that during the trailing support store data_write asserts with data_write_data matching the non-zero word previously supplied on data_read_data.
Forbidden: Do not reference internal CPU signals or subcomponents, do not introduce back-to-back data hazards, stalls, or control transfers, and do not count the support store transaction as newly covered evidence.

## Publica — incremento 4

Behavior: When an arithmetic producer instruction is immediately followed by a dependent arithmetic consumer reading its destination register, the pipeline resolves the distance-1 data hazard via EX/MEM-to-EX forwarding without stalling PC or IF/ID and computes the updated result using the forwarded operand.
Coverage gap: Data hazard forwarding from EX/MEM to EX for back-to-back dependent instructions without NOP padding (strategy section 4)
Prerequisites: Asynchronous reset release, sequential 4-byte PC progression without stalls (lote-001-caso-01), and hazard-free word store data bus observation (lote-002-caso-01).
New factor: EX/MEM-to-EX operand forwarding across back-to-back dependent instructions without stalling
Stimulus: A sequential instruction stream that first initializes a base address register with spacing, then executes an arithmetic immediate producer instruction immediately followed with no intervening padding by a dependent arithmetic immediate consumer instruction reading that destination register, and finally drains the consumer result through a spaced word store.
Support/witness path: Support base-register initialization and a spaced support word store to data memory expose the consumer register value on the public data bus ports after pipeline writeback.
Public observations: instr_addr progresses sequentially by 4 bytes per fetch with no stall cycles; data_write remains low until the support store cycle, where data_write asserts high with word width, the initialized base address, and the consumer result on data_write_data reflecting the forwarded producer value.
Forbidden: Do not read internal forwarding or pipeline signals (such as fwd_a, fwd_b, ex_mem_alu_result, or reg_file); do not insert padding between the producer and consumer; do not combine MEM/WB forwarding, WB-to-ID bypass, load-use hazards, branches, or division in this case.


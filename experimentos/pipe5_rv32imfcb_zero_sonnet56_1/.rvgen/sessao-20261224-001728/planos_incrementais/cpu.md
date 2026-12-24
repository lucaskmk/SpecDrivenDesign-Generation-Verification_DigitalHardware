## Publica — incremento 1

Behavior: After reset is released, a word store of x0 located at the reset address performs exactly one write, in the cycle between the third and fourth rising edges.
Coverage gap: Reset and startup: no witness yet that execution leaves reset and that a store placed at the reset address produces its write transaction on the public data port in the specified startup cycle.
Prerequisites: The passing reset test shows that instr_addr is zero while rst is asserted. No instruction execution, register write, forwarding or control transfer needs to have been witnessed.
New factor: First store transaction after reset release
Stimulus: A minimal program whose first instruction, at the reset address, is an aligned word store of x0 to a nonzero data address formed from x0 and an immediate, followed only by a self-loop halt.
Support/witness path: A Python instruction memory answers instr_addr combinationally. The self-loop only holds the program in a safe state so that extra writes can be detected over a bounded window; it is support and does not count as control-transfer coverage.
Public observations: data_write is low during reset. The first cycle with data_write high is the one between the third and fourth rising edges after release. In that cycle data_addr equals the program's effective address, data_width is the word code and data_write_data is zero. data_write is high for only that one cycle, and no other write occurs during the bounded observation window.
Forbidden: Do not access internal signals or hierarchy. Do not depend on any register being written by earlier instructions. Do not add loads, arithmetic, CSR, floating-point, compressed or trapping instructions. Do not check data_addr, data_width or data_write_data outside the write cycle. Do not claim coverage of the register or CSR reset values, of the halt loop, or of reset asserted mid-operation.

## Publica — incremento 2

Behavior: An integer immediate addition writes its result to a nonzero destination register, and that register keeps the value for a later, hazard-free read.
Coverage gap: Integer register writeback: no passing test shows that a nonzero value produced by an ALU instruction is written to a nonzero integer register and later read from it. The only store so far sources x0.
Prerequisites: Already witnessed: asynchronous reset drives the fetch address to zero; instruction fetch starts at address zero after release; a word store produces exactly one write with the expected address, width and data; a halt self-jump produces no further writes.
New factor: Integer register writeback of an ALU result
Stimulus: Starting from reset, one immediate addition with x0 as source writes a distinctive nonzero value to a nonzero register. Enough independent no-effect instructions follow that the producer has fully retired before the register is read, so neither forwarding nor stalling is involved. A word store then writes that register to a fixed aligned address, followed by a self-jump halt.
Support/witness path: Support only: the no-effect spacing instructions, the word store with x0 as base, and the halt loop. The store's data is the public witness of the register value. The spacing and store behavior are not counted as new coverage.
Public observations: Over a bounded window, the ordered write log holds exactly one write, with the chosen address, word width and full data equal to the value produced by the addition. No extra writes occur after the halt loop is reached.
Forbidden: Do not access internal signals or hierarchy. Do not place the store close enough to the producer to need forwarding or a stall. Do not add other ALU operations, loads, branches, CSR or FP instructions. Do not assert exact write cycle numbers. Do not use reserved or illegal encodings.

## Publica — incremento 3

Behavior: A word load writes the word supplied on data_read_data into a nonzero integer register, and a later hazard-free instruction reads that value.
Coverage gap: No passing case has a value enter the CPU through data_read_data. A word load writing an integer register has no public-port witness (Harness RAM model; load class in Architectural execution and Memory access).
Prerequisites: Asynchronous reset drives the fetch address to zero.; A store after reset appears once on the data port with the expected address, width and data.; A nonzero integer register value written by an earlier instruction is read by a later, hazard-free store.
New factor: word load data writeback
Stimulus: After reset, run one aligned word load from an environment RAM location preloaded with a distinctive nonzero value into a nonzero integer register. Follow it with enough independent no-operation instructions that no load-use stall or forwarding is involved. Then store that register to a different aligned location and enter a halt loop.
Support/witness path: Support only: the spacer instructions remove pipeline hazards. The already witnessed word store exposes the loaded register on the data port, and the halt loop ends the program. None of these counts as newly covered behavior.
Public observations: The complete write log contains exactly one word-width write, at the chosen destination address, whose data equals the preloaded RAM word.; No other write occurs, including during the load.; The halt address is fetched after the store within a bounded number of cycles.
Forbidden: Accessing internal signals, register files or any hierarchy below the public ports.; Placing the consuming store close enough to the load to involve a load-use stall or forwarding.; Adding byte or halfword loads, sign or zero extension, misaligned accesses or floating-point loads.; Asserting data_addr, data_width or data_write_data in cycles that carry no write.; Asserting exact cycle numbers or pipeline timing.; Reserved, illegal or malformed instruction encodings.

## Publica — incremento 4

Behavior: A forward unconditional jal with rd = x0 redirects execution to its target, and the sequential instructions it skips have no architectural effect.
Coverage gap: Control transfer: no witness that a taken forward transfer redirects fetch and that wrong-path stores have no effect. The existing jal-to-self halt loop only shows that the program stays at the halt address. It does not show that younger sequential instructions are discarded.
Prerequisites: Reset restarts fetch at address zero (witnessed by the reset test).; A store reaches the public data port exactly once with the expected address, width and data (witnessed by the first-store test).; Instruction fetch follows instr_addr through a Python ROM up to a jal-to-self halt loop (witnessed by the addi and load tests).
New factor: Discarding of wrong-path instructions after a taken jal
Stimulus: A straight-line program in which a forward jal that discards its link jumps over a short run of marker stores placed immediately after it. At the jump target, one store to a different address than any marker is followed by the halt loop. The stores use only the zero register as data and base, so the case has no register dependency.
Support/witness path: Support only: the single store at the jump target shows that execution reached the target, using the store behavior already witnessed. The halt loop bounds the run. Neither counts as newly covered behavior.
Public observations: The ordered write log, taken from data_write, data_addr, data_width and data_write_data, contains exactly the one target store.; No write to any skipped marker address appears, including during a drain period after the halt loop is reached.; instr_addr reaches the halt loop address after the target store, within a bounded number of cycles.
Forbidden: Checking a link value, or using jalr, conditional branches, compressed instructions, backward jumps or traps.; Register or data dependencies, loads, or multicycle operations.; Asserting redirect penalty cycle counts or exact write cycle numbers.; Forbidding fetches of wrong-path addresses, since only their architectural effects are constrained.; Accessing internal signals or hierarchy.


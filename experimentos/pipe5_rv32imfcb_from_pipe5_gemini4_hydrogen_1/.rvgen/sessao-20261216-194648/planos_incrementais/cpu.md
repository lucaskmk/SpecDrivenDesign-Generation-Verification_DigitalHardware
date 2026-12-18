## Publica — incremento 6

Behavior: When instruction memory delivers 16-bit compressed instructions whose lowest two bits are not both one, the CPU decodes them as compressed and advances instr_addr by 2 bytes per cycle in sequential execution without asserting data_write.
Coverage gap: RV32C 16-bit compressed instruction fetch and sequential 2-byte PC progression (IALIGN = 16)
Prerequisites: Asynchronous active-high reset clears instr_addr to zero and deasserts data_write; Sequential 4-byte PC progression after reset release
New factor: 16-bit compressed instruction fetch advancing sequential PC by 2 bytes
Stimulus: After releasing reset, feed a consecutive sequence of legal 16-bit compressed integer register-immediate instructions from instruction memory.
Support/witness path: Direct observation on public output ports instr_addr and data_write; no support transaction is required.
Public observations: After reset release, instr_addr starts at zero and advances by 2 bytes per cycle across the compressed sequence while data_write remains deasserted on every cycle.
Forbidden: Do not access internal signals or subcomponent hierarchy; do not mix control transfers, pipeline stalls, or data memory writes into this case; do not use illegal, reserved, or unallocated instruction encodings.

## Publica — incremento 7

Behavior: An unconditional jump resolves in the execute stage, redirects instruction fetch to the jump target address, and flushes the two younger speculative instructions in the fetch-decode and decode-execute stages so they commit no memory writes.
Coverage gap: Unconditional control transfer redirect flushing younger speculative instructions
Prerequisites: Asynchronous reset clears instr_addr to zero and deasserts data_write; Sequential four-byte instruction fetch advances instr_addr after reset release; Hazard-free word store drives registered data_addr, data_write, data_width, and data_write_data during the memory stage
New factor: Unconditional jump control redirect with speculative pipeline flush
Stimulus: After initializing a base address and distinct store values in general-purpose registers with hazard-free padding, execute an unconditional jump targeting a later word store while placing two speculative word stores in the immediately following sequential instruction slots, followed by trailing no-operation instructions.
Support/witness path: Use hazard-free register initialization before the jump and a word store at the jump target to witness execution at the redirected address on the external data bus.
Public observations: instr_addr redirects to the jump target address after fetching the two sequential shadow slots; data_write stays deasserted during the cycles corresponding to the two flushed shadow store instructions; data_write, data_addr, data_width, and data_write_data assert for the target word store after redirection
Forbidden: Do not inspect internal pipeline registers, flush signals, or register-file state; Do not test link-register writeback forwarding, conditional branches, or compressed jumps in this case; Do not use hardcoded machine-code encodings instead of legal assembly source

## Publica — incremento 7

Behavior: Fetching a 32-bit instruction located at a halfword-aligned address advances instr_addr by 4 bytes to the next halfword-aligned address, transitioning cleanly from and back to 2-byte PC increments for adjacent 16-bit compressed instructions while keeping data_write inactive.
Coverage gap: Mixed 16-bit and 32-bit sequential fetch alignment (IALIGN=16) advancing PC by 4 bytes from a halfword-aligned address
Prerequisites: Asynchronous reset clears instr_addr to zero and keeps data_write inactive; Sequential 4-byte PC progression across 32-bit instructions; Sequential 2-byte PC progression across 16-bit compressed instructions
New factor: Fetching a 32-bit instruction from a halfword-aligned address
Stimulus: After releasing reset, feed a hazard-free sequential stream of independent register-immediate operations beginning with a 16-bit compressed instruction, followed immediately by a 32-bit instruction at the resulting halfword-aligned address, and followed by another 16-bit compressed instruction.
Support/witness path: Directly observable on the public instr_addr and data_write output ports without support memory transactions.
Public observations: instr_addr increments by 2 bytes across the initial 16-bit compressed instruction; instr_addr increments by 4 bytes across the halfword-aligned 32-bit instruction; instr_addr increments by 2 bytes across the subsequent 16-bit compressed instruction; data_write remains inactive throughout the entire mixed-length instruction stream
Forbidden: Do not inspect internal signals or pipeline registers; Do not introduce control transfers, traps, memory accesses, or data hazards; Do not use a uniform stream of only 16-bit or only 32-bit instructions

## Publica — incremento 8

Behavior: When an integer word load is immediately followed by an ALU instruction that reads the loaded destination register, the pipeline freezes the fetch address for one cycle, injects a bubble into EX, and forwards the loaded data from MEM/WB so the consumer computes the expected result.
Coverage gap: Integer load-use pipeline stall and MEM/WB-to-EX forwarding of the loaded word to an immediately following dependent consumer
Prerequisites: Asynchronous reset and sequential 4-byte instruction fetch progression; Hazard-free integer word load from data_read_data into a general-purpose register; Hazard-free integer word store driving registered data bus ports; Distance-1 EX/MEM-to-EX integer forwarding without stalling
New factor: One-cycle load-use pipeline stall triggered by an immediate consumer of an integer word load
Stimulus: A short straight-line RV32I sequence that initializes a base address register and executes a word load into a non-zero destination register followed immediately, without intervening instructions, by an immediate arithmetic instruction reading that loaded register.
Support/witness path: Support base-address setup instructions, NOP padding after the dependent arithmetic instruction, and a trailing support word store write the computed consumer result to virtual RAM so the loaded operand and its forwarded value are observable on the external data bus.
Public observations: instr_addr holds the fetch address constant for one extra cycle during the load-use stall before resuming sequential progression; data_write remains deasserted during the load transaction and the injected pipeline bubble; data_addr, data_width, data_write, and data_write_data during the support store cycle reflect the arithmetic result derived from the loaded word
Forbidden: Do not inspect internal pipeline registers, hazard_unit signals, forwarding selectors, or register file arrays; Do not combine control transfers, compressed instructions, floating-point loads, or traps into this test; Do not use zero register x0 as the load destination

## Publica — incremento 8

Behavior: Freezing PC and IF/ID for one cycle while injecting a bubble into ID/EX when a dependent ALU instruction immediately follows LW, then forwarding the loaded value from MEM/WB into EX.
Coverage gap: Integer load-use data hazard stall (Test strategy 4: 1-cycle stall when an integer load in EX is followed immediately by a dependent integer consumer)
Prerequisites: Asynchronous reset and sequential 4-byte PC progression (test_cpu_sequential_pc_after_reset_release); Hazard-free LW reading external data_read_data into a GPR (test_cpu_lw_hazard_free_word_read_mem_wb); Hazard-free SW observing GPR state via data_addr, data_width, data_write, and data_write_data (test_cpu_mem_word_store_bus_transaction)
New factor: One-cycle integer load-use pipeline stall on an immediate LW-to-ADDI dependency
Stimulus: Scenario class: initialize a base address register using an immediate arithmetic instruction, execute a word load from that base address into a non-zero destination register, immediately follow the load with an immediate addition reading that loaded register with zero intervening filler instructions, then drain with neutral instructions before storing the addition result to memory.
Support/witness path: Support setup loads a non-zero word base address into the pointer register before the focal load; support observation provides the target word on data_read_data during the load's memory phase and executes a trailing word store of the consumer's destination register after pipeline drain so the forwarded result appears on the external data bus.
Public observations: Observe instr_addr holding the same fetch address for one extra cycle during the load-use stall before resuming sequential four-byte progression, data_write staying deasserted throughout the load, stall, and consumer cycles, and the trailing support store asserting data_write with word width, the target store address, and the exact sum of the loaded word and immediate operand on data_write_data.
Forbidden: Do not insert NOPs between the load and its dependent consumer; Do not inspect internal pipeline registers, forwarding selectors, or stall signals; Do not use x0 as the loaded destination register; Do not assume unaligned data addresses

## Publica — incremento 8

Behavior: An unconditional forward jump resolved in EX redirects instruction fetch to the target address while flushing the two younger speculative instructions in the fetch-decode and decode-execute stages so they commit no memory writes.
Coverage gap: Control transfers and 2-cycle speculative pipeline flush on EX-stage redirect (Test strategy item 3)
Prerequisites: Asynchronous reset, sequential 4-byte instruction address progression, immediate arithmetic initialization, and hazard-free word store bus transactions already have passing witnesses.
New factor: EX-stage control redirect flushing two speculative shadow instructions
Stimulus: Initialize a base pointer register using non-zero immediate arithmetic, then issue an unconditional forward jump discarding its link address, place two speculative word store instructions to distinct offsets immediately after the jump in the two shadow slots, and place a distinct non-zero support word store instruction at the jump target.
Support/witness path: Support immediate arithmetic establishes the memory base pointer and a support word store at the jump target witnesses completion of execution at the redirected target on the external data bus.
Public observations: Instruction address advances sequentially across the jump and two speculative fetch slots before redirecting to the target address; data write enable remains inactive for both flushed shadow stores and activates for a single cycle at the target store with the target store address, word width, and stored value.
Forbidden: Do not access internal pipeline registers, flush signals, or register files; do not include branches, link-register comparisons, loads, multi-cycle units, CSRs, or floating-point instructions; do not calculate encodings, hex literals, or clock-step scripts.

## Publica — incremento 8

Behavior: When an integer word load in the execute stage is immediately followed by a decode-stage instruction that reads the loaded non-zero destination register, the pipeline stalls program counter fetch progression for one cycle, inserts a bubble into execute, and delivers the loaded word to the consumer without corrupting data memory writes.
Coverage gap: Integer load-use hazard stall (1-cycle pipeline freeze when a word load is immediately followed by a dependent consumer)
Prerequisites: Asynchronous reset clears instruction address and suppresses data writes; Sequential four-byte instruction fetch progression after reset release; Hazard-free word load reads external data into a general-purpose register; Hazard-free word store drives registered data bus outputs for one cycle
New factor: One-cycle integer load-use pipeline stall
Stimulus: Initialize a base address register with hazard-free padding, issue a word load into a non-zero destination register, place an arithmetic immediate consumer reading that loaded register in the very next instruction slot without padding, and follow after hazard-free padding with a support word store of the consumer result to data memory.
Support/witness path: Support setup initializes the base address register and external read word prior to the focal load-to-consumer pair; after hazard-free padding, a support word store writes the consumer destination register onto the external data bus so the loaded-and-transformed value is observed on public ports.
Public observations: Instruction address repeats once for a single stall cycle after the consumer enters decode before resuming four-byte progression; Data write remains inactive during the word load, stall cycle, and arithmetic consumer execution; Support word store asserts data write for one cycle with word width, target address, and data matching the loaded word transformed by the consumer
Forbidden: Do not inspect internal pipeline registers, register files, or hazard-unit signals; Do not insert padding between the word load and its immediate dependent consumer; Do not combine branches, jumps, compressed instructions, traps, CSRs, or floating-point instructions in this test case

## Publica — incremento 9

Behavior: An unconditional forward JAL with destination x0 redirects instruction fetch to the target address upon reaching EX while flushing the two speculative shadow instructions in IF/ID and ID/EX into NOP bubbles so a shadow store never asserts data_write, and execution resumes cleanly at the target.
Coverage gap: Control transfer redirect in EX with speculative flush of the two younger shadow instructions (Strategy class 3: JAL redirect and speculative flush)
Prerequisites: Asynchronous reset clearing instr_addr and data_write (test_async_reset_instr_addr, test_cpu_async_reset_instr_addr); Sequential 4-byte PC progression after reset release (test_cpu_sequential_pc_after_reset_release); Hazard-free word store transaction on the registered MEM data bus (test_cpu_mem_word_store_bus_transaction)
New factor: EX-stage JAL control redirect flushing speculative shadow slots
Stimulus: A hazard-free setup initializes a base address register and a non-zero data register with NOP spacing, followed by a forward JAL targeting x0. Two speculative word store instructions occupy the two sequential shadow slots immediately after the JAL, and a separate witness word store resides at the jump target address.
Support/witness path: Support: the initial register setup and NOP spacing establish known store operands using already-verified sequential execution, and the word store at the jump target serves as a public-port witness confirming normal post-redirect execution through MEM.
Public observations: instr_addr advances sequentially through the JAL and its two shadow fetch slots, then redirects directly to the jump target address and continues sequentially from there.; data_write remains deasserted during the cycles corresponding to the flushed shadow stores, proving both speculative instructions became NOP bubbles.; data_write asserts for a single cycle when the target witness word store reaches MEM, with data_addr, data_width for word access, and data_write_data matching the target witness store.
Forbidden: Do not test conditional branches, link-register writeback, JALR, compressed jumps, traps, or MRET in this case.; Do not allow any speculative shadow store to assert data_write.; Do not inspect internal pipeline signals or register files.

## Publica — incremento 9

Behavior: When an unconditional JAL instruction reaches the EX stage, the CPU redirects PC to the jump target address and flushes the two younger speculative instructions in IF/ID and ID/EX to NOP bubbles so they never reach MEM or assert data_write.
Coverage gap: Control transfer redirect and speculative pipeline flush (Strategy 3: JAL redirect and shadow-slot suppression, currently untested)
Prerequisites: test_cpu_sequential_pc_after_reset_release (sequential 4-byte PC progression after reset release); test_cpu_mem_word_store_bus_transaction (hazard-free word store transaction on data_addr, data_write, data_width, and data_write_data)
New factor: EX-stage unconditional JAL control redirect flushing younger speculative instructions
Stimulus: Scenario class: execute a short integer setup of a data base pointer using hazard-free spacing, followed by an unconditional JAL jumping forward over a block of instructions containing a speculative word store in the immediate shadow slots, and place a distinct word store at the jump target followed by trailing NOPs.
Support/witness path: Support: base-pointer initialization before the jump provides the address register, and a distinct support word store at the jump target witnesses execution resuming at the redirected PC; the speculative word store placed in the shadow slots immediately after JAL is never executed if flushed properly.
Public observations: instr_addr progresses sequentially through the JAL fetch and its two speculative shadow-slot fetches, then jumps directly to the target instruction address without fetching further instructions from the skipped block; data_write remains 0 during all cycles corresponding to the flushed shadow-slot speculative store; data_write asserts 1 for one cycle when the support word store at the jump target reaches MEM, with expected data_addr, data_width, and data_write_data
Forbidden: Do not inspect internal pipeline registers, flush signals, or register file signals; Do not combine branch comparisons, compressed links, or traps in this case; Do not test illegal or malformed encodings


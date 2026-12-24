## Publica — incremento 1

Behavior: After reset is released, a non-control-transfer instruction advances the fetch address from the reset address to the next sequential word address when it completes.
Coverage gap: Sequential next PC: outside reset, completing an instruction that is not a jump or taken branch advances instr_addr by four. The current suite only shows that instr_addr is zero while reset is asserted.
Prerequisites: Asynchronous reset drives instr_addr to zero, already witnessed by test_reset_drives_instr_addr_to_zero.
New factor: Sequential PC advance
Stimulus: Starting from the reset state with reset released, complete a single legal register-immediate instruction that targets x0, so that it depends on no earlier register state and has no control-transfer or memory effect.
Support/witness path: Support only: a reset pulse establishes the known starting address. The focal result is directly visible on instr_addr, so no register or memory witness transaction is needed.
Public observations: instr_addr is at the reset address before the instruction completes, including after reset is released with no instruction yet completed. It is at the next sequential word address after the instruction completes. data_write stays inactive for this instruction.
Forbidden: Do not access internal signals or hierarchy. Do not add jumps, branches, loads, stores or register probes. Do not assert register write-back or ALU results. Do not use reserved or illegal encodings. Do not sweep multiple instructions or immediate values.

## Publica — incremento 2

Behavior: A legal store instruction executed outside reset asserts the data write strobe combinationally in its own cycle.
Coverage gap: STORE class outside reset: no existing witness shows data_write ever asserted. The accumulated tests only observe it low for a non-store. This store witness is also the prerequisite for later public register read-back.
Prerequisites: Asynchronous reset drives the fetch address to zero (already witnessed).; A non-store instruction keeps data_write low and advances the PC sequentially (already witnessed).
New factor: Store opcode asserts data_write
Stimulus: After a reset pulse and with reset released, present a single legal byte store that uses the zero register as both base and source with a zero offset. This needs no prior register state.
Support/witness path: Support only: the existing reset sequence establishes the known PC and all-zero registers. The focal behavior is directly visible on public ports, so no further witness transaction is needed.
Public observations: data_write is high for the store while reset is low, after combinational settling.; data_width shows the byte encoding for this store, which confirms that the observed strobe belongs to the presented store transaction.
Forbidden: Do not access internal signals or submodule hierarchy.; Do not load or depend on nonzero register values.; Do not add nonzero offsets, other store widths or byte-lane sweeps.; Do not test store gating during reset in this case.; Do not use reserved, illegal or malformed encodings.; Do not claim register write-back, operand routing or load behavior as covered.

## Publica — incremento 3

Behavior: For a store with base register x0, data_addr equals the sign-extended S-type offset across all 32 bits, with the low bits preserved.
Coverage gap: No witness yet shows that an instruction immediate reaches data_addr as a sign-extended, unmasked effective byte address. The existing store case uses a zero offset and never checks data_addr.
Prerequisites: Asynchronous reset drives instr_addr to zero (witnessed); A legal store outside reset raises data_write and selects its access width (witnessed)
New factor: Store immediate offset forming the effective address on data_addr
Stimulus: After a reset pulse and release with no rising edge, present a legal byte store that uses x0 as both base and source, with a negative offset that is not a multiple of four. Observe the combinational outputs after they settle.
Support/witness path: No support sequence is needed. Register x0 always reads zero, so the effective address comes only from the offset and is directly visible on data_addr before any rising edge.
Public observations: data_addr equals the full 32-bit sign-extended offset, with its low bits not cleared; data_write is asserted for the store; data_width indicates a byte access
Forbidden: Internal or hierarchical signals; Register loads, or any dependence on nonzero register contents; Applying a rising clock edge to execute the store; Sweeping multiple offsets, immediate bits or store widths; Misaligned halfword or word accesses; Reserved or illegal instruction encodings

## Publica — incremento 4

Behavior: A legal JAL with a nonzero forward offset other than the sequential step redirects the fetch address to the current PC plus its J immediate when the instruction completes.
Coverage gap: Next-PC selection for an unconditional jump (JAL: next PC = PC + J) has no public-port witness. The suite only shows the reset PC and the sequential PC + 4. The self-loop, branch targets, JALR targets and register write-back also remain unwitnessed; this case covers only the direct jump redirect.
Prerequisites: Asynchronous reset drives instr_addr to the reset PC (already witnessed); A completed non-control instruction advances instr_addr sequentially (already witnessed)
New factor: PC redirection by a direct unconditional jump
Stimulus: Starting from the reset PC after reset is released, complete a single direct jump that discards its link (destination x0) and has an aligned forward offset clearly different from the sequential step.
Support/witness path: Support only: apply reset to establish a known PC, using the already witnessed reset behavior. No register or memory setup is needed, and instr_addr directly exposes the focal result.
Public observations: instr_addr holds the reset PC before the jump completes; instr_addr equals the reset PC plus the jump offset after the jump completes; data_write stays deasserted while the jump is presented
Forbidden: Checking or claiming coverage of the link value or any register write; Using JALR, conditional branches, backward offsets or the self-loop; Setting up register state or a non-reset PC; Accessing internal signals or hierarchy; Reserved, illegal or malformed instruction encodings; Enumerating multiple jump offsets


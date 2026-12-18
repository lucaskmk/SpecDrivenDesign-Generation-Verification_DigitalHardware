## Publica — incremento 1

Behavior: Combinational evaluation of csr_illegal as a function of is_csr, csr_op, csr_addr, and rs1_addr, distinguishing legal writable accesses, write-suppressed read-only accesses, unconditional read-only write violations, unencoded operations, unimplemented CSR addresses, and inactive is_csr gating.
Coverage gap: Combinational illegal-CSR detection (csr_illegal) across is_csr gating, unencoded csr_op values, unimplemented csr_addr values, and read-only CSR write suppression.
Prerequisites: Asynchronous reset initialization establishes baseline CSR state (witnessed by test_csr_unit_reset_mstatus).
New factor: Combinational csr_illegal legality evaluation
Stimulus: With reset deasserted, exercise the CSR unit combinationally first with the CSR qualifier inactive across invalid operations, unimplemented addresses, and read-only CSR write attempts, and then with the CSR qualifier active across a writable scratchpad CSR, representative read-only CSRs using both zero and non-zero source register indices across unconditional-write and set-clear operation classes, unencoded operations, and representative unimplemented CSR addresses.
Support/witness path: Directly observable on the public csr_illegal output port without prior state setup or secondary witness transactions.
Public observations: csr_illegal remains deasserted whenever is_csr is inactive, regardless of csr_op, csr_addr, or rs1_addr.; csr_illegal asserts when is_csr is active for unencoded csr_op values and for representative unimplemented csr_addr values.; csr_illegal remains deasserted when is_csr is active for legal operations on a writable CSR and for set-clear operations on read-only CSRs when rs1_addr is zero.; csr_illegal asserts when is_csr is active on read-only CSRs for unconditional-write operations (even with rs1_addr equal to zero) and for set-clear operations with non-zero rs1_addr.
Forbidden: Do not access internal signals or DUT hierarchy outside declared entity ports.; Do not test synchronous CSR writes, trap entry, MRET, or counter progression in this combinational legality case.; Do not exhaustively enumerate all 12-bit CSR addresses; sample representative MRW, RO, and unimplemented addresses.

## Publica — incremento 2

Behavior: Synchronous Zicsr operations update the target writable CSR while presenting the pre-update value on csr_rdata, isolate zero-extended rs1_addr from rs1_data for immediate variants, honor write suppression for zero-index set/clear operations while committing unconditional writes, and preserve CSR state when is_csr is inactive or csr_illegal is active.
Coverage gap: Synchronous Zicsr register and immediate read-modify-write state transitions on an MRW CSR (Strategy 3 synchronous execution)
Prerequisites: Asynchronous reset initialization; Combinational csr_illegal detection
New factor: Synchronous Zicsr state updates on a writable general-purpose CSR
Stimulus: Scenario class targeting the general-purpose scratch CSR outside reset with trap, return, and instruction-retired qualifiers inactive: exercise register-based write, set, and clear operations, immediate write, set, and clear operations with a nonzero source index paired with a distinct register data value, zero-index write suppression on set and clear operations contrasted with unconditional register and immediate writes, and gated or illegal CSR cycles that must leave the stored scratch value unmodified.
Support/witness path: Direct public-port observation via csr_rdata on the scratch CSR before and after each synchronous update cycle; combinational csr_rdata readback provides the public witness for stored state.
Public observations: Pre-update csr_rdata exposes the prior scratch value during an active CSR operation; Post-update csr_rdata reflects register write, set, and clear results; Immediate CSR operations apply zero-extended rs1_addr independently of rs1_data; Zero rs1_addr suppresses set and clear updates while unconditional register and immediate writes still commit; Gated is_csr or illegal CSR cycles leave csr_rdata unchanged
Forbidden: Do not inspect internal CSR signals or hierarchy; Do not assert trap_enter, is_mret, or instret_inc; Do not test WARL field masking, alignment outputs, trap priority, or 64-bit counter wraparound in this case; Do not enumerate all CSR addresses

## Publica — incremento 3

Behavior: Combinational csr_rdata decoding maps every implemented csr_addr to its distinct writable CSR, constant CSR, or read-only counter mirror, and returns zero for unimplemented addresses.
Coverage gap: Strategy 2: CSR address decoding and combinational readback routing across all 16 implemented CSR addresses, read-only mirrors, constants, and unimplemented CSR addresses
Prerequisites: Asynchronous reset readback of mstatus on csr_rdata; Combinational csr_illegal classification across csr_addr classes; Synchronous Zicsr register write and pre/post-edge readback on mscratch
New factor: Full CSR address map decoding on csr_rdata
Stimulus: After leaving reset, use legal register-based CSR write operations as support to populate every writable CSR (mstatus, mtvec, mscratch, mepc, mcause, mtval, minstret, minstreth, mcycle, and mcycleh) with distinct, non-zero patterns that fit within writable field widths and half-word alignment. With CSR write qualification inactive and instruction-retire increment disabled, sweep csr_addr across all sixteen implemented CSR addresses (all writable CSRs, the read-only counter mirrors cycle, cycleh, instret, and instreth, and the constant CSRs misa and mhartid) as well as representative unimplemented CSR addresses.
Support/witness path: Support sequence establishes distinct non-zero state in every writable CSR using the previously verified Zicsr register-write path; the focal observation sweeps csr_addr with write qualification inactive and samples combinational csr_rdata through the public port.
Public observations: csr_rdata
Forbidden: Access to internal VHDL signals or CSR registers via hierarchy; WARL bit-masking edge tests or mtvec_out/mepc_out alignment verification; Trap entry (trap_enter) or trap return (is_mret) transitions; 64-bit counter wraparound carry or write-versus-increment precedence

## Publica — incremento 4

Behavior: Explicit synchronous writes to the mstatus CSR update only the writable MIE and MPIE bits, keep the MPP privilege field fixed to machine mode, and force all other WARL bits to zero.
Coverage gap: WARL field masking on explicit writes to mstatus (strategy item 4)
Prerequisites: Asynchronous reset readback of mstatus, combinational csr_illegal checking, combinational csr_rdata address decoding for mstatus, and synchronous unconditional register CSR writes are all already witnessed in the passing suite.
New factor: WARL field masking on synchronous writes to mstatus
Stimulus: Support: after releasing asynchronous reset, select the mstatus CSR address with CSR write qualification enabled and a nonzero source register index while trap entry, trap return, and retired-instruction increment remain inactive. Focal scenario: apply an all-ones data operand followed by an all-zeros data operand using unconditional register CSR writes targeting mstatus.
Support/witness path: Combinational csr_rdata readback of the mstatus address directly witnesses the masked value committed into mstatus through public ports.
Public observations: csr_illegal stays low during both write cycles; csr_rdata on the mstatus address reads back with only MIE, MPIE, and machine-mode MPP asserted after the all-ones write, and reads back with MIE and MPIE cleared while machine-mode MPP remains asserted and all other bits stay zero after the all-zeros write.
Forbidden: Do not test misa writes, mtvec_out or mepc_out alignment, trap entry, MRET, 64-bit counter increment or carry, asynchronous reset from non-reset values, or internal hierarchy signals.


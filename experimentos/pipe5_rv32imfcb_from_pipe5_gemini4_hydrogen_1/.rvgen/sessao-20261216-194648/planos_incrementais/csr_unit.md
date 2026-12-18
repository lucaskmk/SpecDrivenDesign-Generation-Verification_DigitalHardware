## Publica — incremento 1

Behavior: Combinational evaluation of csr_illegal from csr_addr, csr_op, and csr_we_req against the implemented CSR map in the post-reset state without mutating architectural state.
Coverage gap: Combinational legality checking (csr_illegal) for csr_op encodings, unimplemented csr_addr decoding, and read-only CSR write requests
Prerequisites: Asynchronous reset initialization verified by test_csr_unit_reset_mstatus
New factor: Combinational csr_illegal legality classification
Stimulus: With reset deasserted and all synchronous commit, trap, return, floating-point, and retired-instruction strobes inactive, apply combinational probes covering all eight CSR operation codes on an implemented writable register, implemented read-only registers with write request cleared versus asserted alongside zero write data, and representative unimplemented CSR addresses.
Support/witness path: Use post-reset stabilization with synchronous update strobes inactive so the combinational legality logic is observed directly through csr_illegal and csr_rdata on the public ports.
Public observations: csr_illegal is asserted for the two invalid CSR operation codes and deasserted for the six valid operation codes on an implemented writable CSR; csr_illegal is deasserted when csr_we_req is inactive on implemented read-only CSRs and asserted when csr_we_req is active even with zero csr_wdata; csr_illegal is asserted and csr_rdata is zero for unimplemented CSR addresses
Forbidden: Do not access internal CSR storage or combinational decode signals; Do not perform synchronous state writes or alter mstatus.FS in this case; Do not rely on malformed instruction words outside the declared csr_op interface

## Publica — incremento 2

Behavior: A legal committed CSR write updates the writable scratch CSR according to the selected operation (replace, bitwise OR, or bitwise AND-NOT with the prior value), whereas deasserting commit, deasserting write-enable, or presenting an illegal operation preserves the prior register value.
Coverage gap: CSR write operations and commit gating (strategy item 4: synchronous replace, bitwise set, and bitwise clear updates with commit, write-enable, and legality gating on a writable CSR)
Prerequisites: Asynchronous reset initialization of CSR state; Combinational legality classification and readback of the scratch CSR
New factor: Synchronous gated CSR read-modify-write update on a writable register
Stimulus: With the scratch CSR holding a non-zero baseline value having distinct bit groups, exercise every legal replace, set, and clear CSR operation under active commit and write-enable using a non-trivial write operand that produces pairwise distinct outcomes, along with blocked write attempts where commit is inactive, write-enable is inactive, or the operation is illegal.
Support/witness path: Release reset, establish the baseline value in the scratch CSR using a committed legal replace operation, and observe the resulting register contents through the combinational CSR read-data output while addressing the scratch CSR.
Public observations: CSR read-data reflects the exact replaced, bitwise-OR, and bitwise-AND-NOT values after each legal committed write; CSR read-data remains unchanged when commit is inactive, write-enable is inactive, or legality indicates an illegal operation
Forbidden: Do not access internal CSR storage signals or hierarchy; Do not combine trap entry, trap return, floating-point state updates, WARL field masking, or counter rollover in this case; Do not hardcode expected values using identical source operands that fail to distinguish replace, OR, AND-NOT, and unchanged states

## Publica — incremento 3

Behavior: Each implemented CSR address maps to its distinct underlying storage or constant/mirror source without cross-register aliasing, while read-only counter mirrors reflect their corresponding machine counter halves and misa preserves its fixed value on legal write attempts.
Coverage gap: CSR address decoding and mirror isolation across all nineteen implemented CSR addresses (Test strategy item 2)
Prerequisites: test_csr_unit_reset_mstatus (post-reset mstatus accessibility and baseline value); test_csr_unit_combinational_legality (combinational csr_rdata and csr_illegal evaluation); test_csr_unit_write_ops_and_commit_gating (committed CSR write updates on a single CSR)
New factor: Address decoding across all implemented CSRs including read-only mirrors
Stimulus: Following asynchronous reset deassertion, establish a distinct valid pattern in every writable CSR across the full map using committed register-replace writes (keeping floating-point state enabled, trap base word-aligned, exception PC halfword-aligned, and counter values distinct across lower and upper halves), attempt a legal committed write to the architecture identification CSR, and then sweep every implemented CSR address with a read-only control operation.
Support/witness path: Support sequence: deassert reset and commit one distinct write per writable CSR (and one ignored write to misa) in order to populate unique observable states, writing the cycle counter halves last or accounting for elapsed cycles while holding instruction-retired strobe inactive; Public witness: sweep csr_addr across all nineteen implemented CSRs with csr_we_req inactive and observe csr_rdata and csr_illegal.
Public observations: csr_rdata returns the unique expected value for each of the nineteen implemented CSRs without aliasing between registers or between lower and upper counter halves; cycle and cycleh return the same values as mcycle and mcycleh respectively; instret and instreth return the same values as minstret and minstreth respectively; misa retains its constant capability word despite a committed write and mhartid reads zero; csr_illegal remains deasserted for every implemented CSR during read-only access and during the legal misa write
Forbidden: No inspection of internal VHDL signals or register arrays; No WARL reserved-bit saturation or mstatus.FS-off illegality gating checks; No trap entry, MRET execution, or floating-point flag/dirty strobe assertions; No counter rollover boundary or asynchronous reset from non-zero state checks; No unimplemented CSR address sweeps already covered by the combinational legality test

## Publica — incremento 4

Behavior: Evaluate csr_illegal for floating-point CSRs versus a non-FP CSR and observe fs_off_out across all four mstatus.FS encodings for both read-only and write-requested accesses.
Coverage gap: Combinational legality gating of floating-point CSRs (fflags, frm, fcsr) and fs_off_out across all mstatus.FS states (Off, Initial, Clean, Dirty)
Prerequisites: Asynchronous reset into default Initial mstatus.FS state, combinational csr_illegal checking, and committed CSR writes to mstatus already have passing witnesses.
New factor: mstatus.FS field value
Stimulus: After asynchronous reset, use committed CSR writes to mstatus to cycle mstatus.FS through Off, Initial, Clean, and Dirty states. In each state, present the addresses of fflags, frm, fcsr, and mscratch on csr_addr under valid read-only and write-requested CSR operations without committing writes to those probed registers.
Support/witness path: Support: committed CSR writes to mstatus configure each mstatus.FS state; focal witness: combinational observation of csr_illegal and fs_off_out while probing FP and non-FP CSR addresses.
Public observations: Assert fs_off_out is active only when mstatus.FS is Off, assert csr_illegal is active on fflags, frm, and fcsr for both read-only and write-requested accesses when mstatus.FS is Off and inactive when mstatus.FS is Initial, Clean, or Dirty, and assert csr_illegal remains inactive on mscratch across all mstatus.FS states.
Forbidden: Do not reference internal signals, do not combine trap_enter, mret_exec, fp_commit, fp_dirty, or instret_inc strobes, and do not repeat unimplemented or read-only CSR legality sweeps unrelated to mstatus.FS.


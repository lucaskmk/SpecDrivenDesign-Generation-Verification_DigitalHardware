## Publica — incremento 1

Behavior: A legal RW write to mscratch, a plain unmasked read/write CSR, is stored on the rising clock edge. csr_rdata shows the old value before that edge and the written value after it.
Coverage gap: No witness yet that a legal CSR write changes state on a rising clock edge. The only passing test reads the mstatus reset value while reset is asserted, so RW storage and the old-value-before-edge read are unproven.
Prerequisites: csr_rdata returns the addressed CSR's current value through the public read port (witnessed by the mstatus reset-value smoke test)
New factor: clocked CSR write storage
Stimulus: After reset is released with all event inputs inactive, present one valid RW access to mscratch with a nonzero data pattern that differs from its reset value. Let a single rising edge commit it, then deassert the access and keep mscratch addressed.
Support/witness path: Support only: assert and then release reset to start from a known state, with a running clock. No other CSR transaction is needed, because the csr_rdata read port directly observes the stored value.
Public observations: Before the committing edge, csr_rdata for mscratch shows the reset value, not the data being written; csr_illegal is low during the access; After the edge, with the access deasserted, csr_rdata for mscratch shows the written data
Forbidden: Accessing internal signals or hierarchy; RS or RC operations; CSRs with field masks or read-only CSRs; Unknown CSR addresses or illegal accesses; Asserting trap, return, flag, dirty or retire events; Checking counter values or FS behavior

## Publica — incremento 2

Behavior: Deasserting csr_valid suppresses the CSR write of an otherwise legal RW request.
Coverage gap: A CSR write happens only when csr_valid is asserted. No current test shows that an otherwise complete write request with csr_valid deasserted leaves state unchanged across a rising edge (Test strategy section 4, the RW case repeated with csr_valid low).
Prerequisites: Reset release and clocking work, as witnessed by the mscratch write test.; A legal RW write to mscratch with csr_valid asserted is stored on the rising edge (lote-001-caso-01).; csr_rdata shows the current mscratch value combinationally (lote-001-caso-01).
New factor: csr_valid deasserted as a write qualifier
Stimulus: After reset release, establish a distinctive nonzero value in mscratch with a normal legal RW write. Then present an RW request to mscratch with a clearly different write value and a nonzero source indication, but with csr_valid deasserted, and let one rising edge pass. All trap, return, flag, dirty and retire inputs stay inactive.
Support/witness path: Support only: the initial legal RW write to mscratch, confirmed by reading it back through csr_rdata, makes retention distinguishable from a reset value or an overwrite. This write path is already covered and is not counted as new coverage.
Public observations: csr_illegal is deasserted while the request with csr_valid low is presented.; csr_rdata for mscratch shows the previously established value before the rising edge.; csr_rdata for mscratch still shows the previously established value after the rising edge.
Forbidden: Accessing internal signals or hierarchy.; Testing RS, RC or the read-only operation code.; Testing read-only, unknown or FP CSR addresses.; Asserting field masks, trap, return, flag, FS or counter behavior.; Sweeping multiple CSR addresses or multiple write values.

## Publica — incremento 3

Behavior: A valid RS access with csr_src_nonzero asserted sets the requested bits of mscratch and preserves the bits already set.
Coverage gap: Operations (strategy section 4): no witness yet for the RS operation with a nonzero source, where the new value is the old CSR value ORed with the write data. The accumulated suite proves only direct RW replacement and suppression of a write by csr_valid.
Prerequisites: Reset release, a legal RW write to mscratch stored on the rising edge, and combinational read-back of the old and new values through csr_rdata. All are witnessed by the passing suite.
New factor: Set-bits combination of the old value with the write data
Stimulus: After reset release, use a legal RW access to preload mscratch with a mixed bit pattern. Then present a valid RS access to mscratch with csr_src_nonzero asserted, using a mask that includes bits both already set and clear in the old value, and that leaves some old set bits unselected. This lets the OR result be told apart from replacement, clearing, toggling and no write.
Support/witness path: Support only: preload mscratch with a legal RW write and confirm the stored value on csr_rdata before the focal access. This does not count as new coverage.
Public observations: Before the rising edge of the focal access, csr_illegal is deasserted and csr_rdata shows the preloaded old value. After the edge, csr_rdata shows the bitwise OR of the old value and the mask.
Forbidden: No internal signal access. No RC, RS with csr_src_nonzero deasserted, read-only or unknown addresses, FP CSRs, field-masked CSRs, trap, return, flag, dirty or retire events. No reserved or illegal instruction encodings. No sweep over multiple CSRs or operand values.

## Publica — incremento 4

Behavior: csr_illegal is asserted combinationally for a valid write attempt that targets a read-only CSR.
Coverage gap: Access legality condition 2: a write attempt to a read-only CSR must raise csr_illegal. The current suite only ever observes csr_illegal deasserted, on legal accesses or with csr_valid low.
Prerequisites: Already witnessed: known idle values on all inputs, reset entry and release, a valid RW request presented on the CSR port, and csr_illegal observed low for a legal access. No prior CSR state is needed.
New factor: read-only CSR write rejection
Stimulus: Out of reset with all event inputs inactive, present one valid RW access with a nonzero source to a read-only CSR such as mhartid, and observe legality before any committing edge.
Support/witness path: No support transaction is needed, because the focal behavior is directly visible on csr_illegal as a combinational output.
Public observations: csr_illegal is high while the read-only write attempt is presented, checked without relying on a clock edge.
Forbidden: No internal signals or hierarchy. No unknown-address, FS-off, RS or RC zero-source, trap, return, flag or counter scenarios. No address sweep and no extra read-only CSRs. No assertions on behavior other than this legality response.


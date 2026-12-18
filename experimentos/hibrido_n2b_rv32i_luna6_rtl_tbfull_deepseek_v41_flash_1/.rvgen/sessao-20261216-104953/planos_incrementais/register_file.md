## Publica — incremento 1

Behavior: When reset is low and rd_write is high, the register selected by a nonzero rd_addr receives rd_data at a rising clock edge, and an asynchronous read of that register then reflects the written value.
Coverage gap: Synchronous write behavior: no public-port witness shows that a write to a representative nonzero register takes effect on a clock cycle.
Prerequisites: The passing x0-read test already drives clk, rst, rs1_addr, rs2_addr, rd_addr, rd_data, and rd_write, so the write-port inputs and the asynchronous read port have passing witnesses.
New factor: A write to a nonzero register takes effect on a rising clock edge.
Stimulus: With reset deasserted, select a representative nonzero register on rd_addr, present a distinguishable nonzero rd_data with rd_write asserted, advance one clock cycle, then asynchronously read that same register on rs1_addr.
Support/witness path: The asynchronous read of the written register is the observation path; the existing x0 read test supplies the read-port witness.
Public observations: rs1_data equals the distinguishable value written to the selected nonzero register after the clock cycle.
Forbidden: Do not inspect internal register storage; do not target x0 as the write destination; do not rely on falling-edge or between-edge timing; do not enumerate registers or operand values.

## Publica — incremento 2

Behavior: rs2_data asynchronously reflects the value of the register selected by rs2_addr, without waiting for a clock edge.
Coverage gap: Second read port address selection: no test ever asserts rs2_data, so the declared behavior that rs2_data asynchronously reflects the register selected by rs2_addr is entirely unwitnessed.
Prerequisites: A distinguishable nonzero value held in a nonzero register, established by the already-witnessed synchronous write (rd_write=1 on a rising edge) and confirmed on port 1.
New factor: Second read port (rs2_data) selection by rs2_addr.
Stimulus: Scenario class: with a nonzero register already holding a distinguishable value, drive rs2_addr to that register and observe rs2_data asynchronously; then drive rs2_addr to x0 and observe rs2_data.
Support/witness path: Reuse the already-witnessed write path as support: commit a distinguishable value to a nonzero register on a rising edge, then change only rs2_addr and read rs2_data without any clock edge.
Public observations: rs2_data equals the written value when rs2_addr selects the written nonzero register; rs2_data equals zero when rs2_addr selects x0.
Forbidden: Do not inspect internal register arrays or hierarchy; do not make rs1_data behavior the focal claim; do not require falling-edge, write-suppression, or reset behavior in this case.

## Publica — incremento 3

Behavior: A write request with rd_write = '0' does not modify the selected register; the register retains its previously written value.
Coverage gap: write suppression when rd_write is low (write ignored when rd_write = '0')
Prerequisites: A representative nonzero register must already hold a known value and be observable through an asynchronous read. This is witnessed by the existing synchronous write test (lote-001-caso-01).
New factor: rd_write='0' disables the write
Stimulus: Scenario class: establish a known value in a representative nonzero register via an enabled write; then deassert rd_write, keep the same rd_addr, and present a different rd_data at a synchronous write opportunity; afterwards read that register asynchronously.
Support/witness path: The initial enabled write and its asynchronous read confirmation are support, already covered by lote-001-caso-01. The focal observation is the asynchronous read after the suppressed write attempt.
Public observations: The asynchronous read of the selected register (via rs1_data or rs2_data) equals the originally written value, not the newly presented rd_data.
Forbidden: Do not observe internal signals; do not test falling-edge timing, x0 writes, or reset behavior in this case; do not use unknown or high-impedance values; do not enumerate multiple registers or values.

## Publica — incremento 4

Behavior: A write request targeting x0 is ignored; x0 remains hardwired zero after the synchronous write opportunity.
Coverage gap: Writes to x0 are ignored: a write request with rd_write asserted and rd_addr selecting x0 must leave x0 reading zero and must not alter any other register.
Prerequisites: Asynchronous read of x0 returning zero (smoke test).; Synchronous write to a nonzero register committing on a rising edge and visible through an asynchronous read (lote-001).
New factor: Write to x0 is ignored.
Stimulus: After reset, present a write request targeting x0 (rd_write asserted, rd_addr selecting x0) with a nonzero rd_data, let the synchronous write opportunity pass, then asynchronously read x0 and confirm it reads zero.
Support/witness path: Reset the DUT, commit a distinguishable value to a nonzero register (e.g., x1) through an enabled write and confirm it via rs1_data (support, already witnessed by lote-001); then present the x0-targeted write request and observe the asynchronous read of x0.
Public observations: rs1_data (or rs2_data) reads 0x00000000 when addressing x0 after the write attempt.; The previously written nonzero register still reads its committed value.
Forbidden: Inspecting internal register array or internal signals.; Reserved, illegal, unallocated, or malformed instruction encodings.; Exhaustive enumeration of register addresses or data values.; Asserting on unknown or high-impedance address/control behavior.


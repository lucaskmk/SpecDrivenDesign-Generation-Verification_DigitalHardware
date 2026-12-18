## Publica — incremento 1

Behavior: With rst='0', a write presented on rd_addr/rd_data with we='1' at a rising edge updates register rd_addr, and selecting that address on a read port afterwards returns the committed 32-bit value.
Coverage gap: Synchronous write commit with reset inactive: the suite never presents a value on rd_data with we='1' at a rising edge, so no test witnesses that a written value is actually stored in the addressed register and returned by a read port.
Prerequisites: Asynchronous reset forcing the read outputs to zero (witnessed by the existing test), which supplies a known all-zero starting state once reset is released.
New factor: Synchronous write commit (edge-triggered update of the addressed register)
Stimulus: Release reset, then present one nonzero write address together with a distinguishable nonzero write data value while asserting write enable, so the synchronous write port commits the value. Then deassert write enable, select that same register on the first read address port, and observe the read output.
Support/witness path: Support: releasing the already-witnessed asynchronous reset establishes the known zeroed state that makes the written value distinguishable from the default. Public witness transaction: the single committed write, followed by a read of the same register on rs1_data.
Public observations: rs1_data equals, bit for bit, the distinguishable nonzero value that was committed to the selected register (not zero and not a bit-permuted value).
Forbidden: Inspecting or forcing any internal signal, register array, or hierarchy of the DUT; only the declared entity ports may be driven or observed.; Re-asserting the already-witnessed reset-forced-zero relation, or selecting any candidate whose only observable is a zero read.; Sweeping many addresses or data values, or forming a product of addresses and data values, instead of one representative write/read pair.; Adding further new factors inside the same case (second read port independence, read-during-write, write-enable gating, x0 aliasing, address-boundary behavior).; Using reserved, illegal, or unallocated encodings, or requiring semantics not declared in the contract (synchronous reset variant, byte-lane masking, partial reset).

## Publica — incremento 2

Behavior: After a synchronous write to rd_addr=0 with we=1, reading rs1_addr=0 and rs2_addr=0 yields 0x00000000 on both read ports.
Coverage gap: x0 hardwired: a write to address 0 must not change x0; x0 reads as zero after a write to address 0.
Prerequisites: Basic synchronous write and asynchronous read are already witnessed by the approved case (write to a nonzero address and read back). Reset release is witnessed by the smoke test and approved case.
New factor: Write address 0 (x0 hardwired).
Stimulus: With reset released, drive a single synchronous write to address zero with a nonzero data value and write enable asserted, then read address zero on both read ports. Observe that both read outputs are zero.
Support/witness path: The write commit and read back sequence is the same as the approved case, but with rd_addr=0 and rs1_addr=0; no additional support is needed beyond the existing clock and reset release.
Public observations: rs1_data and rs2_data both equal 0x00000000 after the write to address 0.
Forbidden: Do not inspect internal registers; do not assume x0 is implemented as a separate register; do not require checking other registers in this case (that is a separate no-op behavior).

## Publica — incremento 3

Behavior: At a rising edge with rst=0 and we=0, no register changes; rd_addr and rd_data are ignored.
Coverage gap: write enable gating: we=0 must prevent a write from committing
Prerequisites: lote-001-caso-01.py (synchronous write commit and read back) provides a passing witness for preloading a nonzero register with a known value.
New factor: we=0 disables write
Stimulus: Preload a nonzero register with a known value, then attempt a write to the same register with we=0 and a different data value, then read the register and observe the original value.
Support/witness path: lote-001-caso-01.py
Public observations: rs1_data equals the preloaded value after the we=0 write attempt.
Forbidden: Do not observe internal state or use implementation internals; interact only through the declared public ports.

## Publica — incremento 4

Behavior: rs1_data is a function of rs1_addr alone and rs2_data is a function of rs2_addr alone; the two read ports are independent and neither address influences the other port.
Coverage gap: Read-port independence: the two asynchronous read ports have never been observed simultaneously selecting two distinct nonzero registers, so an implementation that ties rs2_data to rs1_addr, swaps the ports, or aliases the second port is not excluded by the current suite.
Prerequisites: A committed synchronous write to a nonzero register is readable on a read port (witnessed by the write-commit-and-read-back case and the we-gating preload case).
New factor: Independent selection of the second read port by rs2_addr.
Stimulus: A scenario in which two distinct nonzero registers hold distinguishable values and the two read ports are driven with those two distinct addresses, observed in both address orderings.
Support/witness path: Reset release followed by two committed writes (the already-witnessed write-commit pattern) establishes the two register values; the focal observation is the pair of read outputs at distinct addresses.
Public observations: rs1_data equals the value committed to rs1_addr and rs2_data equals the value committed to rs2_addr, for both address orderings.
Forbidden: Do not inspect internal register arrays or hierarchy; do not drive rs1_addr equal to rs2_addr; do not use identical values on both ports.


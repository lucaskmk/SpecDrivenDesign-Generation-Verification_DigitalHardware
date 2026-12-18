## Publica — incremento 1

Behavior: A legal CSR read exposes the reset mstatus value without requiring a state update.
Coverage gap: Immediate public visibility of the reset mstatus value after reset deassertion.
Prerequisites: The passing suite witnesses FS=Initial during asynchronous reset.
New factor: Post-reset combinational visibility of mstatus.
Stimulus: A legal, write-suppressed read of mstatus immediately after asynchronous reset, without an intervening state update.
Support/witness path: Use reset to establish the initial state. Keep unrelated events inactive and select a legal CSRRS read with an architecturally zero source. This setup supports the focal read and is not counted as separate coverage.
Public observations: csr_illegal is 0.; csr_read_data reports reset mstatus: MPP is 11, FS is 01, and all other bits are zero.
Forbidden: Do not inspect internal state or hierarchy.; Do not use illegal or malformed instruction stimuli.; Do not add assertions for unrelated reset outputs or subsequent state transitions.

## Publica — incremento 2

Behavior: While reset is asserted, a valid CSR access returns zero read data.
Coverage gap: Reset suppression of CSR read data for a valid access.
Prerequisites: The passing smoke test witnesses the reset FS output.; The approved case witnesses a legal, write-suppressed mstatus read immediately after reset, with the specified nonzero reset value.
New factor: Reset suppression of CSR read data
Stimulus: A legal, write-suppressed mstatus read while asynchronous reset is asserted.
Support/witness path: No additional support transaction is needed; the existing post-reset mstatus read establishes the contrasting nonzero value.
Public observations: csr_read_data is zero while reset is asserted.
Forbidden: Do not inspect internal state.; Do not use unsupported or malformed instruction encodings.; Do not count the existing post-reset read as newly covered.

## Publica — incremento 3

Behavior: An invalid CSR request produces zero read data.
Coverage gap: CSR read-data qualification when csr_valid is deasserted outside reset.
Prerequisites: A legal mstatus read has a passing public-port witness.; The reset mstatus value is nonzero.
New factor: CSR validity qualification of read data
Stimulus: A legal, write-suppressed mstatus read immediately after reset, with CSR validity varied while the other CSR inputs remain fixed.
Support/witness path: Use the enabled mstatus read as support to establish a nonzero read value; it is not newly covered.
Public observations: With csr_valid asserted, csr_read_data shows the reset mstatus value.; With csr_valid deasserted, csr_read_data is zero.
Forbidden: Do not inspect internal state.; Do not change the selected CSR, operation, or source to obtain the disabled observation.; Do not count reset suppression or the enabled read as new coverage.

## Publica — incremento 4

Behavior: A legal CSRRS read remains visible on csr_read_data when csr_rd_is_zero is asserted.
Coverage gap: CSRRS read behavior when the destination is x0
Prerequisites: The suite already witnesses a legal, write-suppressed CSRRS read of reset mstatus with a nonzero destination.
New factor: Destination x0 does not suppress a CSRRS read
Stimulus: A legal CSRRS access to reset mstatus with source x0, destination x0, and commit disabled.
Support/witness path: Reset establishes the known mstatus value; no additional support transaction is needed.
Public observations: csr_illegal indicates a legal access.; csr_read_data exposes the reset mstatus value despite the destination being x0.
Forbidden: Require internal signals or state.; Treat the reset setup as newly covered behavior.; Add an effective CSR write or another focal behavior.


## Publica — incremento 1

Behavior: csr_rdata is a combinational function of csr_addr. When the address changes from mstatus to misa, with no clock edge, csr_rdata returns the misa constant instead of the mstatus value.
Coverage gap: CSR read selection: no test shows that csr_addr selects which CSR drives csr_rdata. The only existing witness reads mstatus at one fixed address during reset, so an implementation that always returns the mstatus reset value would pass.
Prerequisites: Reset state is observable through csr_rdata without a clock edge (witnessed by test_reset_mstatus_read_value).; The mstatus address returns the mstatus reset value (witnessed by test_reset_mstatus_read_value).
New factor: csr_addr-dependent selection of the CSR read value
Stimulus: Drive every input to a known inactive value, with clk held static and valid deasserted, and assert the asynchronous reset. Present the mstatus address and let the combinational logic settle. Then change only csr_addr to the misa address, keep every other input unchanged, and let the logic settle again.
Support/witness path: Support: asynchronous reset establishes known state, and the initial mstatus read is the already witnessed baseline. The focal witness is csr_rdata after only csr_addr changes. No CSR write, instruction commit or clock edge is needed.
Public observations: Support: with the mstatus address selected, csr_rdata equals the contract's mstatus reset read value.; Focal: after only csr_addr changes to misa, csr_rdata equals the misa constant defined in the CSR address map, with no intervening clock edge.
Forbidden: Do not apply a rising clock edge or start a clock.; Do not perform a CSR write or assert valid, is_csr or csr_write.; Do not exercise traps, MRET, FP state updates or counter increments.; Do not sweep the CSR address map or enumerate additional CSRs.; Do not access internal signals or hierarchy.; Do not remove or weaken the existing reset test.

## Publica — incremento 2

Behavior: With rst released and a valid instruction at the commit point, activating the ECALL cause makes trap go from deasserted to asserted combinationally, before any rising clock edge.
Coverage gap: Trap: no passing witness shows that a valid instruction with an active synchronous cause asserts the combinational trap output. The accumulated suite covers only the asynchronous reset value of mstatus and csr_rdata selection by csr_addr.
Prerequisites: Asynchronous reset establishes known state without a clock edge (witnessed by test_reset_mstatus_read_value).; Combinational outputs respond to an input change without a clock edge (witnessed by test_csr_read_selects_misa_by_address).
New factor: Combinational trap assertion caused by is_ecall on a valid instruction
Stimulus: Drive every input to a known inactive value and apply asynchronous reset with the clock held low. Release reset while the clock stays low, then present an ordinary valid non-CSR, non-FP instruction with no cause active as the baseline. Next, activate only is_ecall, leaving every other input unchanged, and let the combinational outputs settle. No rising clock edge occurs in the scenario.
Support/witness path: Support only: asynchronous reset followed by its release gives known state, and the ordinary valid instruction with no active cause gives the trap-deasserted baseline. The focal witness is the trap output, read directly after only is_ecall changes. No CSR write, clock edge or CSR readback is needed.
Public observations: Support baseline: trap is deasserted for the valid ordinary instruction with no active cause.; Focal: trap is asserted after only is_ecall becomes active, with no rising clock edge.
Forbidden: Do not access internal signals or hierarchy.; Do not assert valid while rst is high.; Do not generate a rising clock edge or start a free-running clock.; Do not check mepc, mcause, mtval, mstatus or counter updates resulting from the trap.; Do not assert redirect or redirect_pc, or claim coverage of mtvec target routing.; Do not activate any other trap cause, MRET, CSR access or FP update.; Do not test cause priority or gating by valid.; Do not repeat the mstatus reset read or the misa address-selection check as focal evidence.

## Publica — incremento 3

Behavior: A valid, non-trapping CSR instruction using the plain write operation stores csr_wdata in the addressed full-width writable CSR when it commits.
Coverage gap: Write operation selection: no passing test shows a committed CSR write changing architectural state. Existing witnesses cover only the asynchronous reset value of mstatus, combinational read selection by csr_addr, and combinational trap assertion for ECALL.
Prerequisites: Asynchronous reset establishes known CSR state (witnessed by test_reset_mstatus_read_value); csr_rdata combinationally returns the CSR selected by csr_addr (witnessed by test_csr_read_selects_misa_by_address); A valid instruction with no active cause does not assert trap (witnessed by the baseline of test_ecall_asserts_trap_combinationally)
New factor: Committed update of a CSR by the plain write operation
Stimulus: From reset state, with every trap cause, MRET and FP update input inactive, present one valid CSR instruction that performs a plain write of a distinctive nonzero 32-bit operand to mscratch, and let it commit once. Then make the instruction invalid and read mscratch back through the combinational read port.
Support/witness path: Support only: apply and release asynchronous reset with valid inactive, select mscratch on csr_addr and confirm that it reads zero before the commit. After the commit, deassert valid and keep csr_addr on mscratch so that csr_rdata exposes the stored value. The reset value and read selection are not counted as newly covered.
Public observations: Before the commit, csr_rdata for mscratch shows the old value, zero; After the commit, csr_rdata for mscratch equals the full operand supplied on csr_wdata
Forbidden: Accessing internal signals or any undeclared port; Exercising set, clear or no-operation selectors; Writing more than one CSR or checking field masks, aliases or FP CSRs; Activating any trap cause, MRET, fp_we or fp_flags_we; Asserting counter values or redirect behavior; Using reserved, illegal, unallocated or malformed instruction encodings; Repeating the reset-value, read-selection or ECALL trap cases as the focal behavior

## Publica — incremento 4

Behavior: When a valid ECALL is the only active cause, the rising edge that commits it records the environment-call-from-M-mode cause code in mcause.
Coverage gap: Trap cause and data routing: no test shows that a committed trap updates trap state. The suite only shows that trap asserts combinationally for ECALL. It never clocks a trapping instruction or reads a trap CSR afterwards.
Prerequisites: Asynchronous reset state is readable through csr_rdata (test_reset_mstatus_read_value); csr_addr alone selects which CSR is read (test_csr_read_selects_misa_by_address); A valid ECALL asserts trap combinationally (test_ecall_asserts_trap_combinationally); State committed on a single rising edge is visible through csr_rdata after that edge (test_csr_plain_write_commits_to_mscratch)
New factor: Trap-driven recording of the exception cause in mcause at the commit edge
Stimulus: From the reset state, with mcause selected on the read port, present one valid ECALL with every other cause, CSR access, MRET and FP update inactive. Let it commit on exactly one rising edge, then remove the instruction and keep mcause selected for reading.
Support/witness path: Support only: the asynchronous reset gives mcause a known zero value, and a combinational read before the edge confirms it. After the edge, valid is deasserted and mcause is read through csr_addr and csr_rdata without another edge. The reset, read selection and trap assertion are not counted as new coverage.
Public observations: Before the rising edge, csr_rdata with mcause selected shows the reset value of zero; After the single rising edge with the instruction removed, csr_rdata with mcause selected shows the ECALL cause code (decimal 11)
Forbidden: Accessing internal signals or hierarchy, or requiring a particular implementation structure; Writing mcause or any other CSR through a CSR instruction; Activating any other trap cause, MRET, or FP update, or combining several causes to test priority; Asserting mepc, mtval, mstatus, redirect, redirect_pc or counter behavior as additional focal behavior; Committing more than one instruction or enumerating the other trap causes; Using reserved, illegal, unallocated or malformed instruction encodings as stimulus


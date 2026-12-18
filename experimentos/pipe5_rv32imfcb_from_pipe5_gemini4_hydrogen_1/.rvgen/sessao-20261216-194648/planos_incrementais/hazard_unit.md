## Publica — incremento 6

Behavior: When the EX stage signals a synchronous trap while all other hazard, stall, busy, and redirect inputs are inactive, the hazard unit enables PC update to capture the trap vector and asserts enable and flush on IF/ID, ID/EX, and EX/MEM flush simultaneously.
Coverage gap: Precise EX trap flush behavior when ex_trap is asserted
Prerequisites: test_hazard_unit_normal_advance (normal-advance baseline on the current public interface with all stall, busy, redirect, and trap inputs inactive)
New factor: Asserting the synchronous EX trap signal from the normal-advance baseline
Stimulus: Establish the normal-advance input configuration with all source-use flags, load flags, CSR/MRET flag, busy flags, redirect flag, and trap flag inactive, and then transition only the EX trap input from inactive to active while holding all other inputs steady.
Support/witness path: Direct combinational observation of the six public control output ports (pc_en, if_id_en, if_id_flush, id_ex_en, id_ex_flush, ex_mem_flush) following the single-factor transition on the public ex_trap input port.
Public observations: Before asserting the EX trap input, all six public outputs match the normal-advance state (PC, IF/ID, and ID/EX enabled; all three flush outputs inactive).; After asserting the EX trap input, PC enable, IF/ID enable, IF/ID flush, ID/EX enable, ID/EX flush, and EX/MEM flush are all active simultaneously.; The flush/enable invariant holds: IF/ID enable is active whenever IF/ID flush is active, and ID/EX enable is active whenever ID/EX flush is active.
Forbidden: Do not simultaneously assert div_busy, fpu_busy, ex_redirect, csr_stall, or load-use hazards in this single-factor baseline case.; Do not inspect or depend on internal VHDL signals or non-declared ports.; Do not use removed legacy ports such as id_opcode.

## Publica — incremento 7

Behavior: When the multicycle floating-point unit busy flag is active and no precise trap is present, the hazard unit freezes the program counter, fetch-decode register, and decode-execute register without flushing those stages, and flushes the execute-memory register to insert a drain bubble while preserving the flush-enable invariant.
Coverage gap: Multicycle floating-point execution busy stall when fpu_busy is asserted
Prerequisites: Normal-advance combinational baseline with all hazard, busy, redirect, and trap inputs inactive, already witnessed by the passing smoke test.
New factor: Multicycle floating-point busy stall activation via fpu_busy
Stimulus: Scenario starting from the normal-advance baseline with all hazard, redirect, trap, and busy inputs inactive, then asserting only the multicycle floating-point busy input while keeping trap, integer divider busy, branch redirect, CSR serialization, and integer or floating-point load-use conditions inactive.
Support/witness path: Direct combinational driving of the public control inputs and observation of all six pipeline enable and flush output ports after combinational settling.
Public observations: The six control outputs transition from normal advance to deasserting pc_en, if_id_en, if_id_flush, id_ex_en, and id_ex_flush while asserting ex_mem_flush, and neither stage flush is asserted while its stage enable is deasserted.
Forbidden: Do not assert trap, integer divider busy, redirect, CSR serialization, or load-use conditions at the same time; do not access internal signals; do not include encodings, literals, Python, Cocotb, clock edges, or test steps.

## Publica — incremento 8

Behavior: Combinational assertion of ID-stage stall control outputs when a CSR instruction or MRET is in IF/ID while at least one older valid instruction occupies ID/EX or EX/MEM, transitioning back to normal advance once both upstream execution stages are drained.
Coverage gap: CSR/MRET serialization stall (csr_stall) gating on id_is_csr_or_mret with id_ex_valid and ex_mem_valid
Prerequisites: test_hazard_unit_normal_advance
New factor: CSR/MRET serialization stall activation when older pipeline stages hold valid instructions
Stimulus: Combinational scenario class with traps, multicycle busy signals, redirects, and load-use hazards inactive, evaluating normal-advance baseline when pipeline stages are drained or the instruction is not a CSR/MRET, contrasted against ID-stage stall outputs when id_is_csr_or_mret is active alongside valid instructions in ID/EX or EX/MEM.
Support/witness path: Direct combinational observation of the six hazard_unit output ports (pc_en, if_id_en, if_id_flush, id_ex_en, id_ex_flush, ex_mem_flush) with no external support sequence required.
Public observations: Normal-advance outputs (pc_en asserted, if_id_en asserted, if_id_flush deasserted, id_ex_en asserted, id_ex_flush deasserted, ex_mem_flush deasserted) when id_is_csr_or_mret is deasserted regardless of id_ex_valid and ex_mem_valid; Normal-advance outputs when id_is_csr_or_mret is asserted while both id_ex_valid and ex_mem_valid are deasserted; ID-stage stall outputs (pc_en deasserted, if_id_en deasserted, if_id_flush deasserted, id_ex_en asserted, id_ex_flush asserted, ex_mem_flush deasserted) when id_is_csr_or_mret is asserted while id_ex_valid or ex_mem_valid is asserted; Flush/enable invariant holds on IF/ID and ID/EX outputs across all evaluated combinations
Forbidden: Do not activate ex_trap, div_busy, fpu_busy, ex_redirect, id_ex_mem_read, or id_ex_fp_mem_read; Do not access internal DUT signals or hierarchy; Do not reference undeclared ports such as id_opcode

## Publica — incremento 9

Behavior: When ID/EX holds a valid floating-point load with id_ex_fp_mem_read active and no higher-priority trap, multicycle busy, or redirect is asserted, matching id_ex_rd_addr against an active floating-point source (id_uses_fs1, id_uses_fs2, or id_uses_fs3) triggers an ID-stage stall on (pc_en, if_id_en, if_id_flush, id_ex_en, id_ex_flush, ex_mem_flush) while preserving the flush-enable invariant.
Coverage gap: Floating-point load-use hazard detection (fp_load_use via id_ex_fp_mem_read and active floating-point source matching)
Prerequisites: Normal-advance baseline with all hazard, busy, redirect, and trap inputs inactive (test_hazard_unit_normal_advance)
New factor: floating-point load-use stall assertion via id_ex_fp_mem_read
Stimulus: Starting from the normal-advance baseline with trap, multicycle busy, redirect, CSR or MRET serialization, and integer load-use conditions inactive, configure a valid instruction in the ID/EX boundary whose destination register matches an active floating-point source operand in the IF/ID boundary while keeping floating-point memory read disabled, then enable floating-point memory read to trigger the floating-point load-use stall.
Support/witness path: Direct combinational drive and observation on hazard_unit public ports, using the normal-advance baseline with matching floating-point source and destination indices before enabling id_ex_fp_mem_read.
Public observations: Normal-advance baseline outputs (pc_en, if_id_en, if_id_flush, id_ex_en, id_ex_flush, ex_mem_flush) equal (1, 1, 0, 1, 0, 0) while id_ex_fp_mem_read is inactive; ID-stage stall outputs (pc_en, if_id_en, if_id_flush, id_ex_en, id_ex_flush, ex_mem_flush) equal (0, 0, 0, 1, 1, 0) when id_ex_fp_mem_read is active with a matching active floating-point source; Flush-enable invariant holds (if_id_flush <= if_id_en and id_ex_flush <= id_ex_en)
Forbidden: Do not assert ex_trap, div_busy, fpu_busy, ex_redirect, id_is_csr_or_mret, id_ex_mem_read, id_uses_rs1, or id_uses_rs2; Do not drive legacy port id_opcode; Do not inspect or depend on internal signals of hazard_unit


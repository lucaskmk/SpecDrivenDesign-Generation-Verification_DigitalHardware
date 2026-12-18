## Publica — incremento 1

Behavior: When neither EX/MEM nor MEM/WB write enables are active and all source and destination register indices are distinct non-zero values, forwarding_unit drives no-forwarding on both EX operand selectors and deasserts both WB-to-ID bypass enables.
Coverage gap: no_hazard / no_bypass baseline (all write enables inactive with distinct non-zero register indices)
Prerequisites: none
New factor: no-hazard baseline output deassertion
Stimulus: Combinational input configuration representing a pipeline state with no register write enables active, no load in EX/MEM, and mutually distinct non-zero register indices assigned to every ID source, EX source, EX/MEM destination, and MEM/WB destination port.
Support/witness path: Direct combinational observation on public output ports fwd_a, fwd_b, wb_bypass_a, and wb_bypass_b (no support sequence required).
Public observations: fwd_a equals the no-forwarding selection (zero); fwd_b equals the no-forwarding selection (zero); wb_bypass_a equals inactive (zero); wb_bypass_b equals inactive (zero)
Forbidden: Do not inspect or depend on internal VHDL signals or hierarchy.; Do not drive clock or reset signals; the entity is purely combinational.; Do not match any destination register index to any source register index in this baseline scenario.; Do not combine write-enable gating, x0 suppression, load suppression, or active forwarding into this case.

## Publica — incremento 2

Behavior: When the MEM/WB stage writes to a non-zero destination register matching the EX stage first source register and the EX/MEM stage is not forwarding to that operand, fwd_a selects the MEM/WB writeback source while non-matching fwd_b and ID bypass outputs remain inactive.
Coverage gap: EX forwarding selection from the MEM/WB stage (mem_wb_only)
Prerequisites: test_no_hazard_no_bypass_baseline; test_ex_mem_forwarding_a
New factor: MEM/WB writeback forwarding selection for EX operand A
Stimulus: Drive a purely combinational scenario derived from the no-hazard baseline where all unrelated register indices are distinct and non-zero, EX/MEM write enable and load indicator are inactive, MEM/WB write enable is active, and the MEM/WB destination register index matches the EX operand A source register index while remaining distinct from the EX operand B and ID source register indices.
Support/witness path: Direct combinational observation on public output ports fwd_a, fwd_b, wb_bypass_a, and wb_bypass_b without any support sequence.
Public observations: fwd_a equals the MEM/WB forwarding selection code; fwd_b remains at the no-forwarding selection code; wb_bypass_a remains deasserted; wb_bypass_b remains deasserted
Forbidden: Do not match EX/MEM destination to EX operand A in this case; Do not match MEM/WB destination to ID source operands or EX operand B; Do not use zero register x0 as the matching register index; Do not access internal signals or add clock/reset stimuli

## Publica — incremento 3

Behavior: When mem_wb_reg_write is active with a non-zero destination register matching id_rs1_addr while all other source indices remain distinct and ex_mem_reg_write is inactive, wb_bypass_a asserts while wb_bypass_b, fwd_a, and fwd_b remain inactive.
Coverage gap: WB-to-ID bypass activation for operand A (bypass_a_only)
Prerequisites: No-hazard and no-bypass baseline (lote-001-caso-01); MEM/WB writeback matching forwarding baseline (lote-002-caso-01)
New factor: WB-to-ID operand A bypass assertion on non-zero MEM/WB destination match
Stimulus: Combinational no-EX-hazard scenario where all source and destination register indices are distinct non-zero indices except mem_wb_rd_addr matches id_rs1_addr, mem_wb_reg_write is active, and ex_mem_reg_write with ex_mem_mem_read are inactive.
Support/witness path: Direct combinational observation on the declared forwarding_unit output ports without any sequential support transaction.
Public observations: wb_bypass_a asserts active; wb_bypass_b remains inactive; fwd_a selects no forwarding; fwd_b selects no forwarding
Forbidden: wb_bypass_a remaining inactive when mem_wb_reg_write is active for a non-zero match on id_rs1_addr; wb_bypass_b asserting when id_rs2_addr is distinct from mem_wb_rd_addr; fwd_a or fwd_b asserting forwarding when ex_rs1_addr and ex_rs2_addr do not match any active writeback destination

## Publica — incremento 4

Behavior: When the EX/MEM stage contains a memory load instruction with ex_mem_reg_write active and ex_mem_rd_addr matching a non-zero ex_rs1_addr while MEM/WB does not match, EX/MEM forwarding is suppressed so fwd_a selects no forwarding.
Coverage gap: load_suppression on EX operand A forwarding (fwd_a) when EX/MEM holds a load instruction (ex_mem_mem_read active)
Prerequisites: no_hazard baseline (lote-001-caso-01); ex_mem_only forwarding on fwd_a (test_ex_mem_forwarding_a)
New factor: Suppression of EX/MEM forwarding by active ex_mem_mem_read on operand A
Stimulus: Drive a single combinational vector matching the EX/MEM operand A hazard scenario with distinct non-zero register indices on unrelated ports, MEM/WB writeback disabled, ex_mem_reg_write enabled, ex_mem_rd_addr equal to ex_rs1_addr, and ex_mem_mem_read asserted to represent a load instruction in EX/MEM.
Support/witness path: Direct combinational observation on public output ports fwd_a, fwd_b, wb_bypass_a, and wb_bypass_b after driving all nine public input ports.
Public observations: fwd_a remains at the no-forwarding selection; fwd_b remains at the no-forwarding selection; wb_bypass_a remains deasserted; wb_bypass_b remains deasserted
Forbidden: Simultaneously asserting MEM/WB hazard match (double-hazard fallback); Testing x0 suppression in the same case; Driving fwd_b or wb_bypass channels active in the same case; Referencing internal signals or clock edges


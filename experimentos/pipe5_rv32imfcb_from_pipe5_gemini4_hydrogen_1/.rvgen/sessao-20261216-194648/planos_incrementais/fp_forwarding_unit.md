## Publica — incremento 1

Behavior: Each EX forwarding output selects the MEM/WB writeback source when MEM/WB register write is enabled and its destination address matches that channel's EX source address while EX/MEM register write is disabled, and returns to no-forwarding when MEM/WB register write is disabled or the addresses differ.
Coverage gap: EX_FROM_MEM_WB (MEM/WB writeback forwarding to EX channels when EX/MEM is non-qualifying)
Prerequisites: Combinational EX forwarding port evaluation and EX/MEM no-forwarding baseline established by test_fp_forwarding_unit_smoke.
New factor: MEM/WB writeback EX forwarding selection when EX/MEM writeback is inactive
Stimulus: Assign mutually distinct non-zero register addresses to all ID source channels, EX source channels, and the EX/MEM destination with EX/MEM write enable deasserted. Align the MEM/WB destination address with one EX source channel at a time while toggling MEM/WB write enable between asserted and deasserted states across channels a, b, and c independently.
Support/witness path: Direct combinational stimulus on the declared input ports and observation of the three EX forwarding select outputs after combinational settling.
Public observations: For the targeted EX channel, the forwarding select output equals the MEM/WB writeback selection code when MEM/WB write enable is asserted and equals the no-forwarding code when MEM/WB write enable is deasserted, while the two non-matching EX channels continuously output the no-forwarding code and all WB-to-ID bypass outputs remain deasserted.
Forbidden: Inspecting internal signals; asserting double-hazard priority with simultaneous EX/MEM write enable; testing load disqualification via ex_mem_fp_mem_read; using register address zero; or writing Python, Cocotb, hex literals, or binary encodings in the scenario description.

## Publica — incremento 2

Behavior: Combinational assertion and deassertion of each WB-to-ID bypass enable output (fp_wb_bypass_a, fp_wb_bypass_b, fp_wb_bypass_c) when mem_wb_fp_reg_write is active and mem_wb_fd_addr matches the corresponding ID source operand address (id_fs1_addr, id_fs2_addr, or id_fs3_addr).
Coverage gap: ID_BYPASS control class on fp_wb_bypass_a, fp_wb_bypass_b, and fp_wb_bypass_c
Prerequisites: No-forwarding baseline and mem_wb_fp_reg_write gating across channels a, b, and c (test_fp_forwarding_unit_ex_from_mem_wb); Inactive baseline across fp_wb_bypass_a, fp_wb_bypass_b, and fp_wb_bypass_c when ID source addresses differ from mem_wb_fd_addr (test_fp_forwarding_unit_ex_from_mem_wb)
New factor: MEM/WB writeback-to-ID bypass activation for matching ID source operand addresses
Stimulus: Assign mutually distinct non-zero register indices to all ID source addresses, EX source addresses, and the EX/MEM destination address while keeping EX/MEM write and memory-read controls inactive. Target each ID source channel independently by matching the MEM/WB destination address to that channel's ID source address and toggling the MEM/WB register-write enable from inactive to active and back to inactive, then move the MEM/WB destination address away to a non-matching non-zero register.
Support/witness path: Drive the declared ID source address ports, MEM/WB write-enable port, and MEM/WB destination address port directly while holding EX and EX/MEM ports at distinct non-matching non-zero values, and read the declared bypass and EX forwarding output ports.
Public observations: Only the targeted channel's fp_wb_bypass output asserts active when mem_wb_fp_reg_write is active and mem_wb_fd_addr matches that channel's ID source address, while the other two fp_wb_bypass outputs remain inactive.; The targeted channel's fp_wb_bypass output returns inactive when mem_wb_fp_reg_write is deasserted or when mem_wb_fd_addr no longer matches the ID source address.; All EX forwarding outputs (fp_fwd_a, fp_fwd_b, fp_fwd_c) remain in the no-forwarding state throughout.
Forbidden: Do not access internal signals or DUT hierarchy.; Do not combine other untested factors such as f0 non-suppression, EX/MEM load disqualification, EX/MEM double-hazard priority, or simultaneous multi-channel bypass combinations.; Do not assign EX source addresses or EX/MEM destination addresses that alias with the tested ID or MEM/WB addresses.

## Publica — incremento 3

Behavior: With EX/MEM memory read deasserted and MEM/WB register write deasserted, matching the EX/MEM destination address to an EX source address asserts EX/MEM forwarding exclusively on the matching EX channel only while EX/MEM register write enable is active, leaving non-matching EX channels at no-forwarding and all WB-to-ID bypass outputs inactive.
Coverage gap: EX_FROM_EX_MEM forwarding write-enable gating and independent per-channel selection across channels a, b, and c
Prerequisites: Smoke test verified a single static EX/MEM forwarding match on channel a; approved cases verified baseline no-forwarding, independent per-channel address matching, and write-enable toggling on channels a, b, and c for MEM/WB EX forwarding and WB-to-ID bypass.
New factor: EX/MEM forwarding write-enable gating across independent EX source channels
Stimulus: Hold EX/MEM memory read inactive and MEM/WB write enable inactive while assigning mutually distinct non-zero register addresses to all ID source ports, all EX source ports, and the MEM/WB destination port. For each EX source channel individually, match the EX/MEM destination address to that channel's EX source address, toggle the EX/MEM write enable from inactive to active and back to inactive, and verify return to no-forwarding when the EX/MEM destination address changes away from the channel address while EX/MEM write enable stays active.
Support/witness path: Direct combinational driving of declared address and control input ports with immediate observation of all six declared output ports.
Public observations: The targeted EX forwarding output transitions from no-forwarding to EX/MEM forwarding when EX/MEM write enable activates on an address match and returns to no-forwarding when EX/MEM write enable deactivates or the EX/MEM destination address moves to a non-matching register, while the other two EX forwarding outputs remain at no-forwarding and all three WB-to-ID bypass outputs remain inactive.
Forbidden: Do not activate EX/MEM memory read, do not activate MEM/WB write enable, do not use register index zero, do not alias addresses across channels, and do not inspect or depend on internal architecture signals.

## Publica — incremento 4

Behavior: When ex_mem_fp_reg_write is active and ex_mem_fd_addr matches an EX source address while ex_mem_fp_mem_read is active and MEM/WB is non-qualifying, fp_fwd_k on the targeted channel must suppress EX/MEM forwarding and select the no-forwarding source.
Coverage gap: EX_LOAD_DISQUALIFIED_NO_WB: suppression of EX/MEM forwarding when ex_mem_fp_mem_read is active and MEM/WB does not qualify
Prerequisites: EX_NO_FWD baseline with mutually distinct non-matching addresses; EX_FROM_EX_MEM forwarding qualification across channels a, b, and c with ex_mem_fp_mem_read inactive
New factor: EX/MEM load-read disqualification of EX forwarding
Stimulus: Assign mutually distinct non-zero register indices to all ID source ports, EX source ports, and the MEM/WB destination port with MEM/WB write enable inactive. For each EX channel independently, match ex_mem_fd_addr to that channel's EX source port with ex_mem_fp_reg_write active, and toggle ex_mem_fp_mem_read from inactive to active and back to inactive while non-targeted channels remain on distinct non-matching indices.
Support/witness path: Establish EX/MEM forwarding on one EX channel at a time by holding ex_mem_fp_reg_write active on a matching EX source index with MEM/WB write disabled, then drive ex_mem_fp_mem_read active and inactive to observe combinational disqualification and recovery on fp_fwd_a, fp_fwd_b, and fp_fwd_c.
Public observations: The targeted channel's fp_fwd output transitions from EX/MEM forwarding selection to no-forwarding selection while ex_mem_fp_mem_read is active and returns to EX/MEM forwarding selection when ex_mem_fp_mem_read returns inactive; non-targeted fp_fwd outputs remain at no-forwarding and all fp_wb_bypass outputs remain inactive.
Forbidden: Do not access internal signals; do not simultaneously enable a MEM/WB match; do not test register index f0 or multi-channel shared hazards in the same case.


## Publica — incremento 1

Behavior: Asserting div_busy high while ex_redirect is low and no load-use hazard is present freezes PC, IF/ID, and ID/EX without flushing them and asserts ex_mem_flush high to insert a bubble into EX/MEM.
Coverage gap: div_busy stall control class when no redirect or load-use hazard is active
Prerequisites: Normal advance output state when div_busy is low, ex_redirect is low, and no load-use hazard exists (witnessed by test_hazard_unit_normal_advance)
New factor: div_busy stall assertion
Stimulus: Start from the normal-advance baseline with an OP-IMM instruction class in decode, non-matching register indices, id_ex_mem_read deasserted, and ex_redirect deasserted, then assert div_busy high.
Support/witness path: Direct combinational observation of the six hazard_unit output control ports following input settlement.
Public observations: pc_en is low, if_id_en is low, if_id_flush is low, id_ex_en is low, id_ex_flush is low, and ex_mem_flush is high.
Forbidden: Do not inspect internal signals or DUT hierarchy; Do not combine div_busy with simultaneous ex_redirect or load-use hazard assertions in this baseline case; Do not use unallocated or illegal opcodes

## Publica — incremento 2

Behavior: When ex_redirect is asserted while div_busy is deasserted and no load-use hazard is active, hazard_unit asserts pc_en, if_id_en, if_id_flush, id_ex_en, and id_ex_flush high and keeps ex_mem_flush low, flushing both IF/ID and ID/EX while allowing PC to capture the redirect target.
Coverage gap: EX control redirect flush class (ex_redirect asserted with div_busy deasserted and no load-use hazard)
Prerequisites: Normal-advance baseline behavior already has a passing witness in the current suite.
New factor: EX control redirect flush activation via ex_redirect
Stimulus: Purely combinational scenario starting from a normal-advance baseline using an immediate arithmetic instruction class in decode, mutually distinct non-zero register addresses, id_ex_mem_read deasserted, and div_busy deasserted, then asserting ex_redirect high as a single-factor change.
Support/witness path: Direct driving of the declared combinational input ports of hazard_unit and direct observation of all six declared output ports; no sequential support sequence is needed.
Public observations: In the baseline state, pc_en, if_id_en, and id_ex_en are high while if_id_flush, id_ex_flush, and ex_mem_flush are low; once ex_redirect is asserted high, pc_en, if_id_en, if_id_flush, id_ex_en, and id_ex_flush are high while ex_mem_flush remains low.
Forbidden: Do not assert div_busy, do not enable id_ex_mem_read or create a register match for a load-use hazard, do not access internal signals, and do not assume clock or reset ports.

## Publica — incremento 3

Behavior: When div_busy is inactive and ex_redirect is inactive, a valid load instruction in ID/EX targeting a non-zero destination register that matches the rs1 source register of an rs1-reading instruction in IF/ID causes hazard_unit to freeze PC and IF/ID, keep ID/EX enabled with ID/EX flush asserted, and leave IF/ID and EX/MEM un-flushed.
Coverage gap: ID/EX load-use hazard stall detection on a matching rs1 operand (control class C_LU)
Prerequisites: Normal-advance baseline control outputs (C_NORM) already witnessed by the smoke test and approved baseline checks
New factor: Load-use stall activation on a matching non-zero rs1 source dependency
Stimulus: Support: establish a normal-advance baseline with div_busy inactive, ex_redirect inactive, an immediate-arithmetic opcode class in IF/ID that reads rs1 and not rs2, two distinct non-zero register indices on rs1 and rs2, id_ex_rd_addr equal to the rs1 index, and id_ex_mem_read inactive. Focal change: assert id_ex_mem_read active while holding all other inputs constant.
Support/witness path: Read all six declared combinational control output ports under the support normal-advance configuration to establish the baseline, then re-read all six output ports after asserting id_ex_mem_read.
Public observations: pc_en transitions to inactive to freeze PC; if_id_en transitions to inactive and if_id_flush remains inactive to hold IF/ID; id_ex_en remains active and id_ex_flush transitions to active to inject a bubble into ID/EX; ex_mem_flush remains inactive
Forbidden: Do not assert div_busy or ex_redirect simultaneously; Do not set id_ex_rd_addr to zero; Do not set id_rs1_addr equal to id_rs2_addr; Do not use illegal or unallocated opcodes; Do not reference internal signals or non-port names

## Publica — incremento 4

Behavior: Assert the load-use stall control outputs when a valid load in ID/EX targets a non-zero destination register that matches the IF/ID rs2 source register of a two-source instruction class while rs1 does not match.
Coverage gap: Load-use hazard detection on the rs2 operand path for two-source instructions
Prerequisites: Normal-advance control output state when no hazard, redirect, or divider stall is active; Load-use stall activation via id_ex_mem_read assertion on a single matching source register
New factor: Load-use hazard triggering through id_rs2_addr matching id_ex_rd_addr on a two-source opcode class
Stimulus: Set div_busy and ex_redirect inactive, select a two-source instruction class in IF/ID (such as STORE), set id_rs2_addr equal to a non-zero id_ex_rd_addr with a distinct non-zero id_rs1_addr, and transition id_ex_mem_read from inactive to active.
Support/witness path: Establish the normal-advance baseline on the public control outputs with the same two-source instruction class and rs2-to-rd address match while id_ex_mem_read is inactive, then assert id_ex_mem_read alone to observe the transition to the load-use stall outputs.
Public observations: In the support baseline, pc_en, if_id_en, and id_ex_en are high while if_id_flush, id_ex_flush, and ex_mem_flush are low; after asserting id_ex_mem_read, pc_en, if_id_en, if_id_flush, and ex_mem_flush are low while id_ex_en and id_ex_flush are high.
Forbidden: Combining ex_redirect or div_busy with the load-use condition; Matching id_rs1_addr simultaneously with id_rs2_addr or using register zero; Driving unallocated or illegal instruction opcodes; Accessing internal VHDL signals or enumerating redundant register indices


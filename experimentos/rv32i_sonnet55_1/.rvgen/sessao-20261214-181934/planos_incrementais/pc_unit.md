## Publica — incremento 1

Behavior: With rst released away from a clock edge and is_jal, is_jalr and branch_taken all 0, pc stays 0x00000000 until the first rising edge of clk. That edge then commits pc + 4, giving pc = 0x00000004. Non-zero imm and jalr_target values that differ from each other and from 4 must have no effect.
Coverage gap: Sequential path (strategy items 1 and 2): the first rising edge after reset release has no witness. The suite has no clocked behavior at all, so there is no evidence that pc stays 0 after release until an edge, or that an edge with all controls 0 commits pc + 4.
Prerequisites: Asynchronous reset gives pc = 0x00000000 and pc_plus4 = 0x00000004 with no clock edge (witnessed by the existing smoke test test_pc_unit_reset_value).
New factor: A rising clock edge with rst low committing the sequential pc + 4 value
Stimulus: Support: assert reset, which is already witnessed, then release it in the middle of a clock cycle with no rising edge nearby. Drive all three controls to 0. Set imm to a non-zero value other than 4 and jalr_target to a different non-zero value, so a wrong source would be detectable. Run the clock. Observe pc before the first rising edge after release and again just after it.
Support/witness path: Reset assertion, which already has a witness, followed by a mid-cycle release of rst. The only new assertions are pc holding 0x00000000 between release and the first rising edge, and pc after that edge.
Public observations: pc = 0x00000000 after rst is released and before the first rising edge; pc = 0x00000004 shortly after the first rising edge with all controls 0; pc is neither imm nor jalr_target nor 0 after that edge
Forbidden: Asserting is_jal, is_jalr or branch_taken in this case; Releasing rst at the same time as a rising edge; Covering multiple consecutive edges, a changed imm or jalr_target, or reset during operation; Checking pc_plus4 beyond what the existing smoke test already witnesses; Reading internal signals or any hierarchy; Instruction encodings or instruction words

## Publica — incremento 2

Behavior: With is_jalr=1, is_jal=0 and branch_taken=0, the first rising edge after a mid-cycle reset release loads exactly jalr_target. imm and the current pc (0) do not contribute.
Coverage gap: JALR path (is_jalr=1, is_jal=0, branch_taken=0) has no witness. After reset release, the first rising edge has only been shown to commit pc+4. It has not been shown to commit jalr_target. This is also the strategy's mechanism for reaching arbitrary pc values.
Prerequisites: Reset forces pc to 0x00000000 and pc_plus4 to 0x00000004 with no clock edge (smoke test).; pc holds 0x00000000 after a mid-cycle reset release until the first rising edge, and the first edge with all controls 0 gives pc+4 (approved case 1).
New factor: Asserting is_jalr selects jalr_target as the next PC
Stimulus: Scenario class: single-edge JALR from the reset state. Support: hold rst high, release it away from any clock edge, and leave pc at 0x00000000 as in the approved first-edge-after-release case. Use the same reset-release procedure and the same non-zero imm as that case, which is not 4 and not 0. Set a non-zero, even jalr_target that differs from 4, from imm, and from imm+4. Hold is_jal and branch_taken at 0. Change only is_jalr from 0 to 1 relative to the approved case. Apply one rising edge and sample pc after it settles. This is the focal behavior: the edge commits jalr_target.
Support/witness path: Reset assertion and mid-cycle release are support only and are not counted as newly covered. The public witness is the pc output after the first rising edge. It is compared against the three distinct candidates: pc+4, pc+imm (equal to imm here), and jalr_target.
Public observations: pc is 0x00000000 after reset release and before the first rising edge (support precondition only).; pc after the first rising edge equals jalr_target exactly.; pc after the edge differs from pc+4 and from imm.
Forbidden: Do not test jalr_target with bit 0 set in this case.; Do not assert any priority combination (is_jal or branch_taken together with is_jalr).; Do not run multiple edges or advance pc through other paths.; Do not test JAL or branch paths, negative imm, wraparound, or the halt loop.; Do not assert pc_plus4 beyond what is needed.; Do not use internal signals or hierarchy.; Do not repeat the first-edge pc+4 relation with different literals.

## Publica — incremento 3

Behavior: With only is_jal asserted, the first rising edge after a mid-cycle reset release commits pc + imm, computed from the reset pc of zero. It does not commit pc + 4 or jalr_target.
Coverage gap: JAL path (is_jal=1, is_jalr=0, branch_taken=0) selecting pc + imm. Strategy test 3 has no public-port witness. The current suite covers only reset, the first sequential edge after release (pc+4) and the first JALR edge after release.
Prerequisites: Reset forces pc to zero (smoke test and approved case 1); pc holds zero after a mid-cycle reset release until the first rising edge (approved cases 1 and 2); The first edge after release commits a selected source value to pc (approved cases 1 and 2)
New factor: is_jal asserted as the sole control selecting the pc + imm source
Stimulus: Support: hold reset across a clock edge, then release it mid-cycle away from any rising edge, as in the existing post-release cases. This establishes pc at zero. Drive a non-zero, 4-aligned positive imm that is not 4. Drive an even jalr_target that differs from imm, from 4 and from imm + 4. Set is_jal to 1 with is_jalr and branch_taken at 0, then apply exactly one rising edge and sample after it settles.
Support/witness path: Reset asserted across a rising edge, then released mid-cycle. The pc output is read as zero before the focal edge. This repeats the existing release procedure and does not count as new coverage.
Public observations: pc is zero after reset release and before the first edge (support precondition only); After the single rising edge, pc equals the pc + imm value for pc = 0, which is imm; After the edge, pc differs from pc + 4 and from jalr_target, so a wrong source is detectable
Forbidden: Asserting is_jalr or branch_taken in this case; A negative imm, an imm of 0 or 4, or an odd jalr_target; Multi-edge sequences or reaching a non-zero starting pc through a JALR step; Priority-matrix combinations, wraparound, the halt loop and pc_plus4 checks; Internal signals or hierarchy access; Repeating the existing first-edge sequential or JALR relations with different literals

## Publica — incremento 4

Behavior: With only branch_taken asserted, the first rising edge after a mid-cycle reset release commits pc + imm. Starting from pc = 0x00000000 this equals imm, which differs from pc + 4 and from jalr_target.
Coverage gap: Test strategy item 4, branch path: branch_taken = 1 with is_jal = 0 and is_jalr = 0 selecting pc + imm. No current test asserts branch_taken at a rising edge; the existing JAL case only covers is_jal.
Prerequisites: Already witnessed by passing tests: reset forces pc to 0x00000000; pc holds at zero after a mid-cycle release until the first edge; the sequential first edge gives pc + 4; the JALR first edge gives jalr_target; the JAL first edge gives pc + imm.
New factor: Asserting branch_taken as the only control that selects pc + imm
Stimulus: Support: hold reset across one clock edge, then release it mid-cycle away from any edge, as in the existing first-edge cases. Drive a non-zero imm that is not 4 and is 4-aligned, and a distinct even jalr_target. Keep is_jal and is_jalr at 0 and set branch_taken to 1 before the first rising edge after release. Apply exactly one rising edge and sample after it settles.
Support/witness path: Reset hold, mid-cycle release, then the single first rising edge after release. These only establish pc = 0x00000000 and are not counted as new coverage.
Public observations: pc is 0x00000000 after release and before the edge (precondition only). After the one edge, pc equals imm, the golden pc + imm. It is not equal to pc + 4 (0x00000004) and not equal to jalr_target.
Forbidden: Do not add multi-edge sequences, negative or wrapping offsets, the priority matrix, branch_taken toggling from 1 to 0, halt-loop or pc_plus4 checks, reset during operation, or timing and glitch checks. Do not combine branch_taken with is_jal or is_jalr. Do not inspect internals or use a hierarchy path. Do not select an illegal instruction encoding.


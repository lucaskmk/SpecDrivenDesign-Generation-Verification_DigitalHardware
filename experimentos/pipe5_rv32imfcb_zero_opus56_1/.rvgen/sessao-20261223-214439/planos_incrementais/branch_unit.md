## Publica — incremento 1

Behavior: With is_jalr deasserted, target equals pc + imm.
Coverage gap: T6 target source selection, non-JALR side: no test shows that target uses pc as its base when is_jalr is deasserted. The current suite only witnesses the JALR target (rs1_data + imm with bit 0 cleared). It never observes the pc-relative target, link or redirect.
Prerequisites: The passing smoke test test_branch_unit_jalr_target already witnesses that target settles combinationally and that the JALR selection yields rs1_data + imm with bit 0 cleared.
New factor: pc-relative target base selection
Stimulus: Start from the same baseline operands as the smoke test, in which pc, rs1_data and rs2_data are mutually distinguishable bases. Change only the instruction class, from JALR to a valid uncompressed JAL. Keep the offset positive and even, with no address wraparound.
Support/witness path: No support sequence is needed. The behavior is directly observable on the target output after combinational settling.
Public observations: target equals the pc input plus the imm input, which differs from both the rs1_data-based and rs2_data-based sums for the chosen operands
Forbidden: Do not access internal signals or hierarchy, and do not introduce a clock or reset, because the entity declares neither.; Do not assert redirect or link in this case; they belong to later cases.; Do not repeat the JALR target relation as new evidence.; Do not add branch condition decoding, validity qualification, compressed link selection, wraparound, negative offsets or odd sums to this case.; Do not use reserved funct3 branch encodings.

## Publica — incremento 2

Behavior: is_compressed alone selects the increment added to pc to form link: pc plus four when deasserted, pc plus two when asserted.
Coverage gap: T8 link selection: no existing test observes the link output, so the choice between the 32-bit and 16-bit sequential return address has no public-port witness. The suite currently witnesses only the JALR target (rs1_data + imm with bit 0 cleared) and the non-JALR target (pc + imm).
Prerequisites: The passing JAL target case shows that a valid JAL with fully driven inputs settles combinationally and that pc is used correctly as an adder operand.; The passing JALR target smoke case shows that class inputs are decoded and that outputs can be observed without a clock.
New factor: Link increment selection by is_compressed
Stimulus: Reuse the accumulated valid JAL scenario with the baseline pc, immediate and operand values. Observe link with is_compressed deasserted, then change only is_compressed to asserted, hold every other input fixed, and observe link again after combinational settling.
Support/witness path: No support sequence is needed: link is a direct combinational output. The valid JAL class is only the already-witnessed context and is not counted as new coverage.
Public observations: link equals pc plus four when is_compressed is deasserted; link equals pc plus two when is_compressed is asserted and all other inputs are unchanged
Forbidden: Accessing internal signals or any port not declared in the entity; Using a clock, a reset or any assumption of stored state; Changing any input other than is_compressed between the two observations; Asserting redirect, branch conditions or valid gating as newly covered behavior; Repeating the existing JAL or JALR target checks as the focal evidence; Adding address wraparound, a sweep of pc values or a sweep of instruction classes; Using reserved, illegal or malformed instruction encodings

## Publica — incremento 3

Behavior: For an unconditional JAL, redirect follows valid: it is asserted when the instruction is valid and deasserted when it is not.
Coverage gap: T4 validity qualification of redirect. No existing test observes redirect: the accumulated suite checks only target (JALR base with bit-0 clearing, JAL pc-relative) and link (increment selection).
Prerequisites: The JAL class with pc-relative target selection has a passing witness in test_branch_unit_jal_pc_relative_target.; Link generation in a valid JAL context has a passing witness in test_branch_unit_link_increment_selection.
New factor: valid gating of redirect
Stimulus: Combinational scenario using the already witnessed uncompressed JAL context, with every input driven to a defined value and only the JAL class input asserted. Observe the instruction as valid, then change only valid to deasserted and observe again after combinational settling. All other inputs stay fixed.
Support/witness path: None required: redirect is directly observable on a public output port. The JAL context is support only and is not counted as newly covered.
Public observations: redirect is asserted while the JAL is valid.; redirect is deasserted when only valid is deasserted.
Forbidden: Do not assert is_branch or evaluate any branch condition; funct3 condition decoding is a separate, more complex behavior still without evidence.; Do not vary the instruction class, funct3, is_compressed, pc, imm or operands within the case.; Do not present target or link checks as new coverage.; Do not use reserved funct3 encodings or multiple simultaneous class inputs.; Do not use a clock, a reset, undeclared ports or internal signals.

## Publica — incremento 4

Behavior: For a valid conditional branch, redirect equals the result of the comparison selected by funct3, with rs1_data as the left operand and rs2_data as the right operand.
Coverage gap: T1 branch condition decoding: no test asserts is_branch, so there is no public-port evidence that funct3 selects the rs1_data/rs2_data relation that drives redirect for BEQ, BNE, BLT, BGE, BLTU and BGEU. Already witnessed: JALR target with bit 0 cleared, pc-relative target, link increment selection, and valid qualification of redirect for an unconditional jump.
Prerequisites: redirect is observable and asserts for a valid unconditional control transfer (test_branch_unit_jal_redirect_follows_valid); redirect is deasserted when valid is deasserted, so valid can be held asserted as a known qualifier (test_branch_unit_jal_redirect_follows_valid)
New factor: funct3-selected branch condition driving redirect
Stimulus: Hold a valid, uncompressed conditional-branch context with only the branch class input asserted and with pc and imm fixed. For each fixed operand pair, vary only funct3 across the six defined branch conditions. Use three operand relations: equal operands; a pair in which rs1_data is lower than rs2_data as signed but higher as unsigned; and the same pair swapped. Together these relations give each of the six conditions a distinct taken/untaken pattern.
Support/witness path: No support sequence is needed: the component is combinational and the focal behavior is directly observable on redirect after settling. The operand relations are support stimulus that distinguishes the six conditions and are not separately counted as new coverage.
Public observations: With equal operands, redirect is asserted for BEQ, BGE and BGEU and deasserted for BNE, BLT and BLTU; With rs1_data lower as signed but higher as unsigned, redirect is asserted for BNE, BLT and BGEU and deasserted for BEQ, BGE and BLTU; With those operands swapped, redirect is asserted for BNE, BGE and BLTU and deasserted for BEQ, BLT and BGEU
Forbidden: Do not use the reserved funct3 selectors; Do not access internal signals or presume a clock or reset port; Do not assert is_jal or is_jalr, or deassert valid, during the case; Do not re-verify target source selection, JALR bit clearing, link selection or valid qualification as focal behavior; Do not add bit-by-bit operand sweeps, randomized vectors or combined class inputs; Do not vary pc, imm or is_compressed


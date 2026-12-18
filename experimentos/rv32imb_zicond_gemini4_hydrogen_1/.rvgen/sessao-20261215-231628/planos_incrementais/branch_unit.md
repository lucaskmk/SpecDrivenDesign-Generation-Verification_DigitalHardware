## Publica — incremento 1

Behavior: When is_branch is low, branch_taken must remain low even though rs1_data and rs2_data satisfy the equality predicate selected by branch_op.
Coverage gap: Qualification gating override when is_branch is deasserted
Prerequisites: BEQ with equal operands and is_branch asserted produces branch_taken asserted (test_branch_unit_beq_taken_smoke)
New factor: Qualification gating via deasserted is_branch
Stimulus: Drive identical non-zero values onto rs1_data and rs2_data, select the equality branch predicate on branch_op, and deassert is_branch so the predicate is true while branch qualification is disabled.
Support/witness path: Direct combinational observation of branch_taken after driving rs1_data, rs2_data, branch_op, and is_branch on the declared entity ports.
Public observations: branch_taken is low while is_branch is low on a satisfied BEQ predicate
Forbidden: Observing or driving internal DUT signals; Varying operand values or branch_op alongside is_branch; Selecting reserved branch_op encodings; Driving clock edges or assuming sequential state

## Publica — incremento 2

Behavior: When branch qualification is asserted and the equality predicate (BEQ) is selected, any single-bit mismatch between the two 32-bit operands must cause branch_taken to evaluate to logic low (not taken).
Coverage gap: Equality and bit-width sensitivity: BEQ not-taken behavior on unequal operands differing by a single bit
Prerequisites: test_branch_unit_beq_taken_smoke: BEQ evaluates to taken on equal operands with is_branch asserted; test_branch_unit_beq_gating_deasserted: BEQ is suppressed to not-taken when is_branch is deasserted
New factor: Operand inequality detection for BEQ
Stimulus: Hold branch qualification asserted and keep the branch operation selector on equality comparison (BEQ), while driving two 32-bit operands that match everywhere except at a single bit position (such as the most significant bit or least significant bit).
Support/witness path: Direct combinational observation on public output branch_taken; no multi-step support sequence is needed.
Public observations: branch_taken is logic low (not taken) when the two operands differ by a single bit under BEQ with branch qualification asserted
Forbidden: Do not access internal signals or hierarchy; Do not use reserved branch_op encodings; Do not vary is_branch or branch_op simultaneously with operand equality in this case; Do not test multiple unrelated branch predicates in the same case

## Publica — incremento 3

Behavior: With branch qualification asserted, each legal branch_op encoding exclusively selects its specified equality, inequality, signed comparison, or unsigned comparison predicate on rs1_data and rs2_data while preserving operand order
Coverage gap: Selector decoding across all six legal branch_op operations (BEQ, BNE, BLT, BGE, BLTU, BGEU) using distinguishable equal, opposite-sign, and ordered same-sign operand pairs
Prerequisites: Branch qualification gating with is_branch asserted enables predicate evaluation on branch_taken; Full-width bitwise equality detection on rs1_data and rs2_data is witnessed for BEQ
New factor: Legal branch_op predicate selection across BEQ, BNE, BLT, BGE, BLTU, and BGEU
Stimulus: Scenario class holding branch qualification active while evaluating all six legal branch_op predicates across an equal non-zero operand pair, an opposite-sign operand pair with negative first operand and positive second operand, and a same-sign ordered positive operand pair in both operand orders
Support/witness path: Direct combinational observation of public output branch_taken while driving rs1_data, rs2_data, branch_op, and active is_branch
Public observations: branch_taken asserts for BEQ, BGE, and BGEU and deasserts for BNE, BLT, and BLTU on the equal pair; branch_taken asserts for BNE, BLT, and BGEU and deasserts for BEQ, BGE, and BLTU on the negative-versus-positive pair; branch_taken reverses appropriately for BLT, BGE, BLTU, and BGEU when the same-sign ordered operands are swapped while BNE remains asserted and BEQ remains deasserted
Forbidden: Reserved or unallocated branch_op encodings; Deasserting is_branch during this selector decoding scenario; Accessing internal comparator signals or implementation hierarchy; Including hex literals, binary strings, Python code, Cocotb APIs, or clock-based steps

## Publica — incremento 4

Behavior: Verify that signed two's-complement relational comparisons (BLT and BGE) produce exact complementary branch decisions across minimum negative, maximum positive, negative one, and zero operand boundaries without arithmetic subtraction overflow errors.
Coverage gap: Signed relational boundary and sign-bit transition (Strategy 4: BLT and BGE at signed extremes, cross-zero, same-sign boundaries, and equal boundary values)
Prerequisites: Active branch qualification gating, full thirty-two-bit equality sensitivity, and legal branch_op selector decoding on nominal signed and unsigned pairs already have passing witnesses.
New factor: signed two's-complement extreme boundary ordering
Stimulus: Drive thirty-two-bit operand pairs representing equal boundary values (zero, minimum signed negative, maximum signed positive, negative one), adjacent negative pairs near minimum negative and negative one, adjacent positive pairs near maximum positive and small positive values, cross-zero pairs, and extreme opposite-sign spans (minimum negative paired with maximum positive in both operand orders) while branch qualification is asserted and selecting signed less-than and signed greater-or-equal branch operations.
Support/witness path: Direct combinational observation through the public ports by applying each boundary operand pair with branch qualification asserted under the signed less-than and signed greater-or-equal operations and reading branch_taken.
Public observations: branch_taken is deasserted for signed less-than and asserted for signed greater-or-equal on all equal boundary pairs; branch_taken is asserted for signed less-than and deasserted for signed greater-or-equal whenever the first operand is strictly smaller in signed two's-complement order (including minimum negative against maximum positive and negative one against zero), and inverts when the operand order is swapped.
Forbidden: Do not test reserved branch_op encodings, do not mix unsigned relational operations or qualification-deasserted gating into this case, do not reference internal signals, and do not introduce clock or reset interactions.


## Publica — incremento 1

Behavior: shamt presents the five-bit field instr(24 downto 20) verbatim as an unsigned value; it is never sign-extended, never negative, and is independent of the instruction's sign bit and of instr(31 downto 25).
Coverage gap: The shamt output control class (strategy control class 5, the unsigned class of shamt) and its directed vectors have no public-port witness: no test yet drives a stimulus whose sole asserted output is shamt = instr(24 downto 20) as an unsigned five-bit field.
Prerequisites: The existing passing imm_i sign-extension witness establishes the standalone harness: imm_gen is instantiated with only instr driven and all seven outputs are observed combinationally after settling within the timestep. shamt is directly observable at a public port, so no additional support sequence, prior state, or multi-transaction path is required.
New factor: shamt is the unsigned five-bit slice of instr(24 downto 20)
Stimulus: A legal RV32I shift-immediate instruction (SLLI, SRLI, or SRAI) whose shift-amount field holds a representative non-zero value; the public observation is shamt after combinational settling. No clock, reset, memory model, or selector is involved.
Support/witness path: Support: the existing imm_i sign-extension test proves the harness and the settle-then-read observation path; that support behavior is not counted as newly covered. Focal transaction: drive the legal shift-immediate instruction, settle, read shamt. No prior-state or multi-transaction support sequence is needed because shamt is a direct function of instr.
Public observations: shamt equals the unsigned value of the instruction's shift-amount field (instr(24 downto 20)); for a representative non-zero field the observed shamt is that same non-zero value, confirming shamt is not sign-extended and not zero. Only shamt is asserted as the focal behavior.
Forbidden: Do not assert any output other than shamt as the focal behavior; do not reuse the imm_i sign-extension causal relation (different I-field literals) as the new factor; do not select reserved, illegal, unallocated, or malformed instruction encodings; do not inspect internal signals or require implementation internals; do not justify the check by CPU-level behavior or any selector encoding; do not enumerate all 32 shamt values or all instruction words.

## Publica — incremento 2

Behavior: imm_u is the U-type immediate: instr(31:12) appears verbatim in imm_u(31:12) with the low twelve bits forced to zero.
Coverage gap: imm_u output class: the U-type immediate is not sign-extended, with its low twelve bits forced to zero (zero-fill class of imm_u(11:0)).
Prerequisites: imm_gen is instantiated standalone with no clock or reset; instr can be driven and all seven outputs observed combinationally; at least one sign-extended output (imm_i) and one unsigned field (shamt) already have passing witnesses, establishing that outputs are pure combinational functions of instr.
New factor: U-type immediate form: imm_u is the verbatim placement of instr(31:12) with the low twelve bits forced to zero.
Stimulus: A legal RV32I U-type instruction (lui or auipc) whose upper immediate field instr(31:12) is non-zero and whose low instruction bits instr(11:0) are also non-zero, so that any leakage from the low bits into imm_u would be detectable.
Support/witness path: No support sequence is required: imm_gen is purely combinational with no state. The witness is a single transaction: drive instr to the U-type stimulus word and observe imm_u after combinational settling.
Public observations: imm_u(11:0) is zero and imm_u(31:12) equals instr(31:12) verbatim, with no sign extension; the other six outputs are not the focal behavior and are not asserted as newly covered.
Forbidden: Do not assert other outputs as the focal behavior; do not require CPU-level observation or internal signals; do not use illegal, unallocated, or malformed instruction encodings; do not enumerate all instruction words; do not repeat the sign-extension or shamt causal relations as new evidence.

## Publica — incremento 3

Behavior: imm_s correctly extracts the S-type immediate field from instr(31 downto 25) and instr(11 downto 7), sign-extends it to 32 bits, and presents it on the imm_s output port
Coverage gap: S-type immediate extraction (imm_s) with a positive source field, distinguishing the S-field placement from the I-field placement
Prerequisites: imm_i sign extension (witnessed via test_imm_i_sign_extension), shamt field extraction (witnessed via test_shamt_unsigned_field), imm_u verbatim placement and zero-fill (witnessed via test_imm_u_verbatim_and_zero_fill)
New factor: S-type immediate field extraction and sign extension
Stimulus: A legal RV32I store instruction with a positive S-type immediate field value, where the I-type field (instr(31 downto 20)) is zero but the S-type field (instr(11 downto 7)) is non-zero, to distinguish imm_s from imm_i
Support/witness path: None required; this is a direct single-instruction stimulus with no support sequence
Public observations: imm_s output equals the expected sign-extended S-type immediate value; the value is positive and non-zero, confirming correct field extraction from instr(31 downto 25) and instr(11 downto 7) rather than reuse of the I-field
Forbidden: Do not assert other outputs beyond imm_s; do not use illegal or malformed encodings; do not require internal signals; do not combine with other immediate forms in the same test

## Publica — incremento 4

Behavior: imm_b extraction: the B-type immediate field is materialized on the `imm_b` port as the sign-extended 32-bit signed value of that field.
Coverage gap: The B-type immediate output `imm_b` has no public-port witness at all: its scattered source-field placement (instr(31), instr(30 downto 25), instr(11 downto 8), instr(7)) and its sign-extended 32-bit materialization are unobserved. `imm_j` is also unobserved, but it is strictly more complex (wider field, four source groups, plus the bit-20-to-imm_j(11) placement), so it is not the least complex missing behavior.
Prerequisites: Sign extension of a narrow source field to 32 bits is already witnessed by the passing `imm_i` negative-field case (test_imm_i_sign_extension).; Sourcing of instr(11 downto 7) into an immediate output, with the I-type field held at zero so the S/I field cannot stand in, is already witnessed by the passing `imm_s` positive-field case (test_imm_s_positive_field).; No state, no clock, no reset and no support sequence are required: `imm_gen` is purely combinational with a single input port.
New factor: imm_b B-type immediate extraction
Stimulus: A single legal RV32I conditional-branch instruction assembled from source, whose target is a nearby forward label so that the B-type immediate field is a small positive non-zero even offset, while the I-type field instr(31 downto 20) is zero in that encoding. This is a scenario class only; the encoding is produced by the assembler, never written by hand.
Support/witness path: None. The component has one input port and no state, so the shortest witness is the single instruction word itself. The existing `imm_i` sign-extension witness and the existing `imm_s` instr(11 downto 7) witness are prerequisites only; neither is re-asserted here and neither is counted as newly covered.
Public observations: The `imm_b` port, read after the driven instruction word settles, equals the sign-extended signed value of the B-type immediate field assembled from instr(31), instr(30 downto 25), instr(11 downto 8) and instr(7).; No other output port is asserted as evidence for this case.
Forbidden: Do not assert imm_i, imm_s, imm_u, imm_j or shamt as part of this case; repeating an already-witnessed causal relation is not new evidence.; Do not make the forced-zero-bit class of imm_b(0) or the imm_j extraction the focal behavior of this case.; Do not require any internal signal, hierarchy path, or the empty simulator-confirmed inventory.; Do not introduce a clock, reset, enable, or any sequential sampling; the component is purely combinational.; Do not use reserved, illegal, unallocated, or malformed instruction encodings; the stimulus must be legal source accepted by assemble_rv32i.; Do not write binary encodings, instruction words, hex literals, Python, Cocotb calls, clock edges, or step-by-step test procedures in the stimulus description.; Do not enumerate operand or offset combinations, and do not treat the remaining budget as a target to be filled.


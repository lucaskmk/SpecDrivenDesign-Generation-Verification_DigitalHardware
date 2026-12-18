## Publica — incremento 1

Behavior: imm_u is the U-type immediate: instr(31 downto 12) appears on imm_u(31 downto 12) and imm_u(11 downto 0) is forced to zero without sign extension.
Coverage gap: U-type immediate extraction into imm_u has no public-port witness; the passing suite only witnesses I-type imm_i sign extension for a negative immediate.
Prerequisites: Public-port drive of instr and observation of an immediate output after combinational propagation; already established by the passing I-type smoke test. No state, reset, clock, or other output dependency is required.
New factor: U-type immediate extraction into imm_u
Stimulus: A legal U-type instruction word (LUI or AUIPC) with a non-zero upper 20-bit immediate field and a non-zero rd field, so instr(31 downto 12) and instr(11 downto 0) are both non-zero and distinguishable.
Support/witness path: None; imm_u is directly observable from the public instr port in the same combinational evaluation, so no support sequence is needed.
Public observations: Assert only imm_u for this focal case: imm_u(31 downto 12) must equal instr(31 downto 12), and imm_u(11 downto 0) must be all zero.
Forbidden: Do not require internal selectors, parent signals, clock, reset, state, or other immediate outputs as the focal evidence; do not use reserved, illegal, unallocated, or malformed encodings; do not enumerate all patterns; do not count any support behavior as newly covered.

## Publica — incremento 2

Behavior: imm_s is formed from the split S-type fields of instr with sign extension from instr(31)
Coverage gap: S-type immediate extraction into imm_s has no concrete public-port witness
Prerequisites: I-type negative sign-extension boundary already witnessed through public ports via imm_i; U-type upper-field copy and lower-12-bit zeroing already witnessed through public ports via imm_u; imm_gen is purely combinational with no state, so no prior-state prerequisite exists
New factor: S-type immediate extraction into imm_s
Stimulus: Drive instr with a legal assemble_rv32i-accepted S-type store instruction whose instr(31) is 0 and whose instr(31 downto 25) and instr(11 downto 7) are distinct non-zero patterns; only the S-type fields are focal.
Support/witness path: Direct public-port witness only: apply instr, allow combinational propagation, observe imm_s; no support sequence, internal signal, or prior state is needed.
Public observations: imm_s(11 downto 5) equals instr(31 downto 25); imm_s(4 downto 0) equals instr(11 downto 7); imm_s(31 downto 12) is all zero because instr(31) is 0
Forbidden: requiring internal selectors or parent signals; using reserved, illegal, unallocated, or malformed instruction encodings; treating another I-type or U-type literal variant as new evidence; making cross-output consistency the focal behavior of this case; exhaustive enumeration of S-type field patterns

## Publica — incremento 3

Behavior: imm_b is formed by reassembling the scattered B-type fields of instr in the specified order, forcing bit 0 to zero, and sign-extending from instr(31)
Coverage gap: B-type immediate extraction (imm_b) has no public-port witness; J-type immediate extraction (imm_j) also remains unwitnessed but is more complex and is not the focal behavior of this case
Prerequisites: I-type sign extension is already witnessed by the passing smoke case; S-type split-field extraction with zero sign bit is already witnessed by the approved S-type case; U-type upper-field copy with zero low bits is already witnessed by the approved U-type case; legal assemble_rv32i stimulus and combinational public-port driving are already passing
New factor: B-type immediate reassembly
Stimulus: Assemble one legal B-type conditional branch, such as a beq or bne with a negative in-range even offset whose encoded immediate has non-zero patterns in instr(31), instr(7), instr(30 downto 25), and instr(11 downto 8); drive that single assembled instruction word on instr
Support/witness path: Support only: obtain one legal branch word with assemble_rv32i, drive instr, allow combinational propagation, then observe imm_b through the public port; the assembly, drive, and settle steps are support and are not counted as newly covered behavior
Public observations: imm_b(12) equals instr(31) and is '1'; imm_b(11) equals instr(7); imm_b(10 downto 5) equals instr(30 downto 25); imm_b(4 downto 1) equals instr(11 downto 8); imm_b(0) is '0'; imm_b(31 downto 13) are all '1' as sign extension of instr(31)
Forbidden: raw all-zero or all-one instruction words and any reserved, illegal, unallocated, or malformed encodings; asserting imm_i, imm_s, imm_u, or imm_j as the focal evidence in this case; observing internal signals, parent selectors, or implementation internals; exhaustive enumeration of branch offsets; binary encodings, instruction words, hex literals, Python, Cocotb, clock edges, or test steps inside the stimulus

## Publica — incremento 4

Behavior: imm_j is the RV32I J-type immediate extracted from the scattered instr fields with forced zero LSB and sign extension from instr(31).
Coverage gap: J-type immediate extraction into imm_j has no concrete public-port witness: no passing case drives a legal JAL-derived instruction word and observes imm_j.
Prerequisites: Only the public instr input and combinational propagation already exercised by the passing I/S/B/U cases; the stimulus must be a legal JAL source accepted by assemble_rv32i.
New factor: J-type immediate extraction into imm_j
Stimulus: Drive instr with the single assembled word of a legal JAL whose target is backward, so the J-type fields are exercised as a distinct non-homogeneous class; then observe imm_j after combinational propagation.
Support/witness path: Direct public-port observation only: instr drives imm_j combinationally; no support sequence, parent state, or internal signal is needed.
Public observations: imm_j equals the independently computed RV32I J immediate for the same instr, including reassembled scattered fields, imm_j(0) forced to 0, and upper bits sign-extended from instr(31); no other output is asserted as new evidence.
Forbidden: Do not use reserved, illegal, unallocated, malformed, or non-assemblable instruction words; do not observe internals; do not enumerate J offsets exhaustively; do not combine J-type with another control class; do not count the already witnessed I/S/B/U behavior as newly covered.


## Publica — incremento 1

Behavior: A lone non-sign I-field source bit is routed to the matching imm_i output bit, and no other imm_i bit is set. The other four immediates must match the oracle for this word.
Coverage gap: T1 source routing for imm_i: a single non-sign I-field source bit (instr[20]) routed to imm_i bit 0 with no other bit set. The current smoke test only checks the all-ones I-field with instr[31]=1, which cannot distinguish one routed bit from a homogeneous pattern.
Prerequisites: Combinational sign extension of imm_i from instr[31] is already witnessed by the passing smoke test (instr[31]=1 with an all-ones I-field).; The public-port drive-and-wait protocol for a combinational DUT is already witnessed by the smoke test.
New factor: Routing of one non-sign I-field source bit to imm_i.
Stimulus: Drive instr so that the only set bit is one non-sign bit inside the I-field, at the low end of instr[31:20]. instr[31] and every other bit stay at zero. Apply it through the public instr port, wait the combinational settle time, and read all five outputs.
Support/witness path: none
Public observations: imm_i equals the oracle value: only imm_i bit 0 is set, with no sign-copy bits above it.; imm_s, imm_b, imm_u and imm_j equal the oracle values for the same instr word.; All five outputs are read only through the declared ports.
Forbidden: Do not select reserved, illegal or malformed encodings.; Do not reuse the all-ones I-field pattern of the smoke test.; Do not add a clock, reset or any internal signal access.; Do not claim coverage of T2 to T10, the sign-zero boundary, or the other immediate formats through this case.; Do not write binary literals or repeated bit strings.; Do not count the smoke test's sign-copy behavior as a new witness.

## Publica — incremento 2

Behavior: When the sign bit instr[31] is clear, imm_i equals the 12-bit I-field payload zero-extended to 32 bits, with every bit above the boundary (bit 11) reading zero. This is the positive maximum of the I-format sign-extension class.
Coverage gap: I-immediate sign-extension boundary on the non-negative side: instr[31] = 0 with all twelve I-field payload bits set, so imm_i must zero-extend and not sign-fill. Currently only the negative side (instr[31] = 1 with all-ones payload) is witnessed.
Prerequisites: Smoke witness: a word with instr[31] = 1 and an all-ones I-field yields an all-ones imm_i, which establishes that imm_i reads instr[31:20] through the public port.; Approved case witness: a single set I-field bit routes to imm_i bit 0 with instr[31] clear, with all five outputs matching the oracle for that same word.
New factor: The value of instr[31] alone, changed from 1 to 0 while the I-field payload stays all ones.
Stimulus: Scenario class: a legal register-immediate I-type instruction (OP-IMM class) whose 12-bit immediate is the largest positive value, so every payload bit is set and the sign bit is clear. Use a legal assembly source of that form, accepted by assemble_rv32i, and do not use the negative-immediate form already covered by the smoke test.
Support/witness path: test_imm_gen.py::test_imm_gen_i_immediate_sign_extension_smoke (support only: establishes that the all-ones I-field is routed to imm_i; the support behavior is not counted as newly covered)
Public observations: imm_i must equal the 12-bit payload zero-extended to 32 bits, with no sign-copy bits above bit 11.; imm_s, imm_b, imm_u and imm_j must match the independent oracle for the same instruction word.; Outputs are read combinationally after the input is driven and a short settling delay, with no clock applied.
Forbidden: Do not select reserved, illegal, unallocated or malformed encodings.; Do not reuse the negative-immediate case or any single-bit routing case already witnessed.; Do not count the smoke support behavior as new coverage.; Do not add cases for S, B, J or U formats in this increment.; Do not require internal signals, selectors, or hierarchy access.; Do not specify binary encodings, instruction words, hex literals, Python code, Cocotb calls, clock edges or test steps.

## Publica — incremento 3

Behavior: imm_u takes instr[31:12] directly. When instr[31] is set and the other upper-20 bits are clear, imm_u must equal exactly the top bit, with no sign-copy bits below it. This shows that U is not sign-extended, unlike I, S, B and J.
Coverage gap: U-format sign-bit boundary: instr[31] reaches imm_u[31] only, with no sign fill into imm_u[30:12] and the low 12 bits forced to zero.
Prerequisites: Sign-extension fill from instr[31] for imm_i is already witnessed by the smoke test, so the sign-bit concept is established.; Single-bit routing of a non-sign source bit with all five outputs checked against the oracle is already witnessed by lote-001.; Positive I-immediate with zero sign fill is already witnessed by lote-002, so the non-sign-extension behavior of the other formats is isolated from I.
New factor: U-format sign bit routing without sign extension
Stimulus: Support: a legal negative I-type addi is assembled to re-confirm imm_i sign fill through the public port. New case: a legal lui whose 20-bit upper immediate has only its most significant bit set and all lower upper-immediate bits clear. The word is driven onto instr, the design is settled combinationally, and all five outputs are read through the public ports.
Support/witness path: test_imm_gen.py::test_imm_gen_i_immediate_sign_extension_smoke (sign-fill witness for imm_i); lote-002-caso-01.py::test_imm_gen_i_immediate_positive_max_zero_extension (support single-bit and oracle comparison path)
Public observations: imm_u equals the exact expected 32-bit value, with only bit 31 set and bits 30:0 all zero.; imm_u[11:0] reads zero.; imm_i, imm_s, imm_b and imm_j match the independent oracle for the same instruction word.
Forbidden: Do not select reserved, illegal or unallocated encodings; use only legal lui source.; Do not count the support I-type sign-fill witness or the single-bit witness as new coverage.; Do not inspect internal signals, hierarchy, selectors or the opcode decoder.; Do not repeat the I-format causal relation with different literals.; Do not add a clock, reset or additional DUT instance.

## Publica — incremento 4

Behavior: The S-immediate low field bit instr[7] reaches imm_s[0] alone, with instr[31] clear and no other S-field bit set.
Coverage gap: S-format low immediate field routing: instr[7] to imm_s bit 0, with no sign fill (the store-format source-routing class has no passing public-port witness).
Prerequisites: Single-bit I-field routing (instr[20] to imm_i[0]) already passes in lote-001-caso-01.; Positive zero-extension with instr[31] clear already passes in lote-002-caso-01.; Oracle comparison of all five outputs against a legal assembled word already passes in lote-001 and lote-003.
New factor: S-format low-field source routing of instr[7] to imm_s[0].
Stimulus: Support: reuse the approved positive-I and single-bit witnesses to confirm the public port and oracle path. New case: a legal byte store (sb) whose offset is one, so the only set S-immediate bit is its lowest bit, with the instruction sign bit clear. Base and data registers are arbitrary legal registers.
Support/witness path: lote-001-caso-01 (instr[20] single-bit route to imm_i[0]) and lote-002-caso-01 (positive I-field zero extension). Both are support only and are not counted as newly covered.
Public observations: Drive instr with the assembled store word, wait a short combinational delay, then read imm_s.; Assert imm_s equals 0x00000001 (bit 0 set, all bits above it zero, no sign copies).; Compare imm_i, imm_s, imm_b, imm_u and imm_j against the oracle for the same word. This is a cross-check only; the focal assertion is imm_s.
Forbidden: Do not make B-format instr[7] to imm_b[11] the focal behavior; it requires a position transformation and is a later class.; Do not set the S upper field or any bit above imm_s[0] in the focal case.; Do not use a negative offset, since sign fill is a different factor.; Do not use an unallocated or reserved encoding.; Do not repeat the instr[20] causal relation under a new literal.; Do not reference internal signals or hierarchy, and do not add a clock or reset.


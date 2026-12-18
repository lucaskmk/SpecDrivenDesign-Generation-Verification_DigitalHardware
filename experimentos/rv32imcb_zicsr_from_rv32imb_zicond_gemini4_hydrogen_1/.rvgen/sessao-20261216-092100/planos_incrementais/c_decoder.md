## Publica — incremento 1

Behavior: When instr_raw represents a standard 32-bit instruction, c_decoder drives is_compressed low, drives c_illegal low, and forwards instr_raw unchanged to instr_32.
Coverage gap: Length detection and 32-bit pass-through for standard uncompressed instructions
Prerequisites: Baseline compressed instruction detection and expansion witnessed by the smoke test
New factor: 32-bit uncompressed instruction pass-through selection
Stimulus: Drive instr_raw with legal standard 32-bit RV32I instructions covering distinct instruction formats and nonzero upper-halfword bit patterns.
Support/witness path: Direct combinational application on instr_raw and observation of instr_32, is_compressed, and c_illegal.
Public observations: is_compressed is deasserted; c_illegal is deasserted; instr_32 matches instr_raw bit for bit
Forbidden: Do not reference internal signals or decoder sub-blocks; Do not use reserved, illegal, unallocated, or malformed instruction encodings; Do not mix compressed instruction expansion into this test case

## Publica — incremento 2

Behavior: When instr_raw contains a valid Quadrant 1 compressed register-register instruction in its low halfword, c_decoder asserts is_compressed, clears c_illegal, and maps the distinct 3-bit destination/first-source field and second-source field into 5-bit x8..x15 register fields of the canonical RV32I SUB, XOR, OR, or AND instruction in instr_32.
Coverage gap: Compressed 3-bit register field expansion to x8 through x15 in Quadrant 1 register-register arithmetic instructions (C.SUB, C.XOR, C.OR, C.AND)
Prerequisites: Basic 16-bit compressed detection and Quadrant 1 decoding with is_compressed asserted and c_illegal cleared (witnessed by smoke test); 32-bit pass-through distinction when the lowest two bits select non-compressed decoding (witnessed by test_c_decoder_32bit_passthrough)
New factor: 3-bit compressed register field expansion to x8 through x15
Stimulus: A legal sequence of Quadrant 1 compressed register-register instructions covering C.SUB, C.XOR, C.OR, and C.AND with distinct non-equal compressed register operands spanning the full 3-bit register range from x8 to x15, assembled by the legal RV32IMCB_Zicond_Zicsr assembler and driven one compressed instruction at a time in the low halfword of instr_raw.
Support/witness path: Direct combinational observation on the declared public ports instr_32, is_compressed, and c_illegal; no internal signals or multi-cycle support sequence are required.
Public observations: is_compressed is asserted for every compressed Quadrant 1 register-register instruction; c_illegal is cleared for every legal C.SUB, C.XOR, C.OR, and C.AND instruction; instr_32 matches the canonical 32-bit RV32I SUB, XOR, OR, and AND encodings with both source and destination register fields expanded to the corresponding x8..x15 indices
Forbidden: Reserved, illegal, unallocated, or malformed encodings not accepted by assemble_rv32imcb_zicond_zicsr; Inspecting internal signals or VHDL hierarchy; Using equal source and destination register indices that would mask swapped register fields; Mixing immediate-bearing or control-transfer instructions into this increment

## Publica — incremento 3

Behavior: When the low two bits of instr_raw indicate a 16-bit compressed instruction, instr_raw upper halfword bits are ignored and have no effect on instr_32, is_compressed, or c_illegal.
Coverage gap: Upper halfword independence on compressed inputs (Test strategy item 1: single-factor variation of instr_raw upper halfword bits when instr_raw low bits select 16-bit compressed decoding)
Prerequisites: Length detection for 16-bit compressed instructions (test_c_decoder_smoke, test_c_decoder_q1_reg_reg_expansion); Canonical 32-bit expansion of Q1 register-register compressed arithmetic instructions (test_c_decoder_q1_reg_reg_expansion)
New factor: Nonzero upper halfword bits in instr_raw during 16-bit compressed instruction decoding
Stimulus: Present valid 16-bit compressed instructions from already-covered arithmetic classes in the lower halfword of instr_raw while varying the upper halfword between an all-zero halfword and nonzero halfwords sourced from legal assembled instructions.
Support/witness path: Assemble legal compressed arithmetic instructions and legal trailing instructions via assemble_rv32imcb_zicond_zicsr to form combinational instr_raw inputs carrying identical lower halfwords and differing upper halfwords.
Public observations: is_compressed remains high, c_illegal remains low, and instr_32 stays identical to the zero-upper-halfword canonical 32-bit expansion across all upper halfword variations.
Forbidden: Accessing internal c_decoder signals or hierarchy; Using reserved, illegal, unallocated, or malformed instruction encodings; Combining untested compressed immediate permutations or control-transfer instructions into this case

## Publica — incremento 4

Behavior: When decoding a compressed add-immediate instruction with a negative six-bit signed immediate, the sign bit replicates into all upper sign-extension bits of the canonical 32-bit add-immediate instruction while preserving the register field, opcode, function code, compressed flag, and legal status.
Coverage gap: Signed immediate sign extension in Quadrant 1 compressed add-immediate decoding
Prerequisites: Quadrant 1 positive compressed add-immediate decoding (test_c_decoder_smoke); Length detection and 32-bit pass-through (test_c_decoder_32bit_passthrough); Upper halfword independence on compressed inputs (test_c_decoder_upper_halfword_independence)
New factor: Sign extension of negative compressed immediate values in compressed add-immediate expansion
Stimulus: Legal compressed add-immediate instructions targeting non-zero destination registers with negative six-bit immediates and matching positive-immediate counterparts differing only in the immediate sign bit, generated from legal RV32C assembly source.
Support/witness path: Direct combinational stimulus on instr_raw and observation of instr_32, is_compressed, and c_illegal with no internal access.
Public observations: is_compressed asserts active for every compressed add-immediate input; c_illegal remains deasserted for every legal compressed add-immediate input; instr_32 equals the canonical 32-bit add-immediate encoding with all upper immediate sign-extension bits matching the sign of the compressed immediate
Forbidden: Inspecting internal VHDL signals or hierarchy; Driving reserved, illegal, unallocated, or malformed instruction encodings; Mixing other compressed quadrants, jump formats, branch formats, or HINT cases into this expansion; Waiting on clock edges or asserting undocumented ports


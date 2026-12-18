## Publica — incremento 1

Behavior: When instr_raw contains a legal 32-bit uncompressed instruction, rvc_decompressor must deassert is_compressed, keep illegal_c deasserted, and pass instr_raw bit-for-bit onto instr_32.
Coverage gap: Length detection and pass-through for uncompressed 32-bit instructions
Prerequisites: Combinational port evaluation and compressed instruction decoding with illegal_c deasserted (witnessed by test_rvc_decompressor_smoke)
New factor: Uncompressed 32-bit instruction pass-through selection
Stimulus: Apply a legal uncompressed 32-bit RV32I arithmetic or upper-immediate instruction with distinct non-zero upper bits to instr_raw.
Support/witness path: Direct combinational observation of the declared output ports after driving instr_raw; no support sequence is required.
Public observations: is_compressed is deasserted; illegal_c is deasserted; instr_32 matches instr_raw bit-for-bit
Forbidden: Do not use illegal, reserved, or malformed instruction encodings; Do not test multiple unrelated instruction classes in the same case; Do not inspect internal signals or assume clock edges

## Publica — incremento 2

Behavior: When the lower halfword of instr_raw contains a legal compressed instruction, a non-zero upper halfword must be completely ignored and must not alter is_compressed, illegal_c, or the canonical 32-bit expansion on instr_32.
Coverage gap: Upper-halfword isolation when decoding a 16-bit compressed instruction
Prerequisites: Legal Quadrant 1 C.ADDI expansion with an all-zero upper halfword (smoke test) and 32-bit uncompressed pass-through (case 1).
New factor: Non-zero upper halfword isolation during compressed instruction expansion
Stimulus: Present a legal Quadrant 1 C.ADDI compressed instruction in the lower halfword of instr_raw while placing a distinct non-zero legal compressed instruction in the upper halfword.
Support/witness path: Direct combinational observation on the public ports of rvc_decompressor, using a second legal compressed instruction assembled into the upper halfword solely as support to make bits 31 down to 16 non-zero.
Public observations: Assert that is_compressed is high, illegal_c is low, and instr_32 equals the canonical 32-bit ADDI expansion of the lower compressed instruction alone.
Forbidden: Do not hardcode binary encodings or hex literals, do not use reserved or illegal encodings, do not combine this test with a new quadrant or register-expansion class, and do not inspect internal signals.

## Publica — incremento 3

Behavior: Expanding a legal Quadrant 1 C.ADDI instruction with a negative 6-bit immediate asserts compressed detection, clears the compressed-illegal flag, and sign-extends the negative immediate into the canonical 32-bit ADDI immediate field.
Coverage gap: Sign-extension of a negative 6-bit immediate in Quadrant 1 C.ADDI expansion
Prerequisites: Quadrant 1 C.ADDI compressed length detection and positive immediate expansion; Canonical 32-bit instruction output observation via public ports
New factor: Negative 6-bit immediate sign-extension
Stimulus: Apply a legal Quadrant 1 C.ADDI instruction encoding a nonzero 5-bit register and a negative 6-bit immediate with distinct lower immediate bits in the lower halfword of the raw instruction input, while keeping the upper halfword zeroed.
Support/witness path: Drive the assembled compressed instruction directly onto the raw instruction input port and observe the combinational compressed indicator, compressed-illegal flag, and expanded 32-bit instruction output against the assembled canonical 32-bit ADDI reference.
Public observations: is_compressed is asserted; illegal_c is deasserted; instr_32 matches the canonical 32-bit ADDI instruction with the sign-extended negative immediate and matching source and destination register
Forbidden: Do not change the instruction quadrant, operation class, or register field width from the baseline C.ADDI case; Do not reference internal signals or entity hierarchy; Do not use reserved, illegal, or unallocated instruction encodings

## Publica — incremento 4

Behavior: When instr_raw(15 downto 0) holds a legal Quadrant 1 C.SUB instruction with distinguishable three-bit prime register fields, rvc_decompressor asserts is_compressed = 1, keeps illegal_c = 0, and expands rd' into both rs1 and rd slots and rs2' into the rs2 slot as five-bit indices in x8..x15 of a canonical 32-bit SUB instruction.
Coverage gap: Quadrant 1 three-bit prime register expansion (rd' and rs2' mapped with prefix 01 to x8..x15) in compressed register-register arithmetic (C.SUB)
Prerequisites: Compressed length detection (is_compressed = 1) and Quadrant 1 legal expansion (illegal_c = 0) verified on C.ADDI; Uncompressed 32-bit pass-through verified on LUI; Upper-halfword independence verified on Quadrant 1 C.ADDI with non-zero upper halfword
New factor: three-bit prime register field expansion to x8..x15
Stimulus: Drive instr_raw with a legal Quadrant 1 C.SUB instruction using two distinct compressed registers from the x8 to x15 bank in the lower halfword, with the upper halfword cleared to zero, and evaluate the combinational outputs.
Support/witness path: Zero-extended lower-halfword placement on public input instr_raw directly exercises the combinational decompressor without extra setup instructions; assembling the equivalent canonical 32-bit SUB instruction provides the public reference word on instr_32.
Public observations: is_compressed equals 1; illegal_c equals 0; instr_32 matches the canonical 32-bit SUB encoding with rs1 and rd equal to the expanded destination prime register and rs2 equal to the expanded source prime register
Forbidden: Do not use reserved, illegal, or unallocated encodings; Do not reference internal signals or architecture hierarchy; Do not use equal destination and source registers where field swapping or aliasing would be masked; Do not combine multiple new quadrants, immediate permutations, or floating-point opcodes in this case


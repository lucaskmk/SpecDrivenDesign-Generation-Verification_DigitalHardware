## Publica — incremento 1

Behavior: A 32-bit instruction passes through the decompressor unchanged and is reported as not compressed and not illegal.
Coverage gap: Length selection for the 32-bit class (Test strategy sections 4 and 5): no witness shows that an input whose low two bits are both set passes through unchanged, flagged as neither compressed nor illegal. The only passing witness covers one compressed expansion (C.ADDI).
Prerequisites: Driving raw and observing all three outputs after combinational settling, already witnessed by the passing C.ADDI smoke test. No other behavior is required.
New factor: 32-bit length class
Stimulus: One legal, ordinary 32-bit base-integer instruction with nonzero content in its upper half, assembled without compression and presented on raw.
Support/witness path: No support sequence is needed. The component is combinational and the focal behavior is directly observable on its outputs.
Public observations: instr_out equals the full 32-bit raw value bit for bit, is_compressed is deasserted, and illegal is deasserted.
Forbidden: Do not use internal signals, a clock or a reset. Do not use reserved, illegal or malformed encodings. Do not add walking-bit or random sweeps, upper-half independence checks, or further compressed expansions in this case.

## Publica — incremento 2

Behavior: A compressed instruction expands identically when the upper halfword of raw holds unrelated nonzero bits.
Coverage gap: Upper-half independence for compressed encodings (Test strategy 3; contract: raw[31:16] has no effect on any output). The smoke test witnesses a compressed expansion only with a zero upper halfword. The approved pass-through case uses a nonzero upper halfword only in the 32-bit length class, where those bits must be propagated.
Prerequisites: Compressed C.ADDI expansion with a zero upper halfword (witnessed by smoke_c_addi_expansion); Length selection between compressed and 32-bit encodings (witnessed by the smoke test and pass_through_32_bit_instruction)
New factor: Nonzero upper halfword on a compressed input
Stimulus: The same legal C.ADDI as in the smoke test occupies the lower halfword. The upper halfword holds a different legal compressed instruction, as it would when two compressed instructions are fetched together. Only the upper halfword differs from the already witnessed input.
Support/witness path: The neighbouring instruction in the upper halfword is support content, used only to provide legal nonzero bits there. Its own expansion is not asserted and does not count as covered. The focal behavior is directly observable on the three public outputs after combinational settling.
Public observations: instr_out equals the canonical expansion of the lower-halfword C.ADDI alone, the same value the smoke test already witnesses; is_compressed is asserted; illegal is deasserted
Forbidden: Changing the lower-halfword instruction, its registers or its immediate; Reserved, illegal, unallocated or malformed encodings in either halfword; Asserting anything about an expansion of the upper-halfword instruction; Access to internal signals or hierarchy; Clock or reset; Enumerating multiple upper-half patterns or random sweeps

## Publica — incremento 3

Behavior: A compressed register-register instruction maps each three-bit register field to the corresponding register in the range x8 to x15, in its correct source or destination role.
Coverage gap: No passing case shows the mapping of three-bit compressed register fields to registers 8 to 15, or that the two compressed register fields reach their correct roles. The only compressed expansion witnessed so far (C.ADDI) uses a full five-bit register field. Illegal encodings are also unwitnessed, but they are not selected because they have no legal assembly witness.
Prerequisites: A compressed instruction expands to its canonical 32-bit form with is_compressed set and illegal clear (witnessed by the C.ADDI smoke case).; Expansion depends only on the lower halfword (witnessed by the upper-halfword case).
New factor: three-bit compressed register field mapping
Stimulus: One legal compressed register-register subtract (C.SUB) whose destination/first-source register and second-source register are different registers within x8 to x15, chosen so that swapping their roles would change the expansion. Keep the upper halfword zero.
Support/witness path: No support sequence is needed. The component is combinational, so driving raw and letting it settle exposes the focal behavior directly on the public outputs.
Public observations: instr_out equals the canonical 32-bit SUB, with the mapped destination also used as the first source and the other mapped register as the second source.; is_compressed is asserted.; illegal is deasserted.
Forbidden: Accessing internal signals or hierarchy.; Using a clock or reset.; Using reserved, illegal, unallocated or malformed encodings.; Enumerating register numbers or sweeping other register-register operations.; Using the same register for both fields.; Adding immediate, memory, floating-point or control-transfer behavior to this case.

## Publica — incremento 4

Behavior: A negative 6-bit immediate in a compressed instruction is sign-extended to the 12-bit immediate field of the canonical 32-bit expansion.
Coverage gap: Sign extension of a signed compressed immediate (IMM6 with its sign bit set). The only immediate-carrying expansion witnessed so far uses a small positive value, so zero extension of the immediate would pass the current suite.
Prerequisites: Passing witness for the C.ADDI expansion with a positive immediate (smoke_c_addi_expansion); Passing witness that the upper halfword of raw does not affect a compressed expansion (compressed_expansion_ignores_upper_halfword)
New factor: negative immediate sign
Stimulus: A compressed add-immediate with the same register as the existing positive-immediate witness and a negative immediate, with a zero upper halfword. The expected output is the canonical 32-bit add-immediate using the same register and the same negative value.
Support/witness path: No support sequence is needed because the component is combinational. Drive raw once, wait for combinational settling, and observe the outputs directly.
Public observations: instr_out equals the canonical 32-bit add-immediate with the sign-extended negative immediate; is_compressed is asserted; illegal is deasserted
Forbidden: Accessing internal signals or hierarchy; Applying a clock or reset; Using reserved, illegal or malformed encodings; Changing the instruction selector or register relative to the existing C.ADDI witness; Enumerating multiple immediate values or other signed immediate types; Removing or weakening existing assertions


## Publica — incremento 1

Behavior: Expand a legal C.NOP to its canonical instruction.
Coverage gap: Legal compressed instruction decoding is not yet witnessed; the suite only covers the 32-bit pass-through class selected by low bits 11.
Prerequisites: The existing public-port witness for 32-bit pass-through.
New factor: Canonical expansion of a legal compressed C.NOP.
Stimulus: A legal assembler-emitted C.NOP, with the input’s upper half chosen independently of the compressed instruction.
Support/witness path: No support sequence is needed; the compressed instruction itself is the public witness.
Public observations: instr_canonical equals the canonical ADDI x0,x0,0 instruction.; is_compressed is asserted.; instr_raw is the zero-extended original compressed instruction.; illegal is deasserted.
Forbidden: Do not inspect or require internal signals.; Do not claim coverage of other compressed operations, low-bit classes, upper-half independence, or HINT boundaries.; Do not use reserved, illegal, unallocated, or malformed instruction encodings.

## Publica — incremento 2

Behavior: Expand a legal C.SLLI into its exact canonical SLLI instruction.
Coverage gap: Quadrant 10: legal C.SLLI expansion has no public-port witness.
Prerequisites: 32-bit pass-through has a public-port witness.; A legal compressed instruction expansion has a public-port witness.
New factor: C.SLLI canonical expansion
Stimulus: Use a legal assembler-generated C.SLLI with a nonzero destination and nonzero shift amount.
Support/witness path: No support sequence is needed; the C.SLLI stimulus directly exercises the focal behavior.
Public observations: Check the exact canonical SLLI, including its destination, source, and shift amount.; Check that instr_raw is the zero-extended compressed instruction.; Check is_compressed is asserted and illegal is deasserted.
Forbidden: Do not inspect implementation internals.; Do not use reserved or malformed instruction encodings.

## Publica — incremento 3

Behavior: A negative C.ADDI immediate is sign-extended into the canonical ADDI immediate.
Coverage gap: C.ADDI immediate sign extension is not yet witnessed; the existing C.NOP case covers only a zero immediate.
Prerequisites: The suite witnesses legal compressed decoding and exact canonical output with C.NOP.; The suite witnesses preservation of the zero-extended compressed raw instruction.
New factor: Negative C.ADDI immediate sign extension.
Stimulus: Assemble the legal HINT source `c.addi x0, -1` and check its compressed expansion.
Support/witness path: None required.
Public observations: The canonical output is ADDI with x0 as both source and destination and a sign-extended negative immediate.; The raw output is the zero-extended original compressed instruction.; is_compressed is asserted and illegal is deasserted.
Forbidden: Do not inspect implementation internals.; Do not use reserved, illegal, unallocated, or malformed instruction encodings.

## Publica — incremento 4

Behavior: For a compressed instruction, changing only the upper 16 input bits leaves all four public outputs unchanged.
Coverage gap: Compressed decoding must be invariant to changes in instr_data[31:16].
Prerequisites: Existing public-port witnesses cover 32-bit pass-through, C.ADDI negative-immediate expansion, C.NOP expansion, and C.SLLI expansion.; A legal compressed instruction and its expected outputs are already witnessed by the C.NOP case.
New factor: Compressed upper-half insensitivity
Stimulus: Use a legal C.NOP instruction and compare its outputs for two inputs that have the same compressed low half but different upper halves.
Support/witness path: 
Public observations: instr_canonical is the C.NOP expansion for both inputs.; instr_raw is the zero-extended compressed instruction for both inputs.; is_compressed is asserted and illegal is deasserted for both inputs.; All four public outputs match between the two inputs.
Forbidden: Do not inspect implementation internals.; Do not use an illegal or malformed instruction encoding.; Do not require a clock or reset.


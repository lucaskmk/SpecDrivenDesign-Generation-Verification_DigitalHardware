## Publica — incremento 1

Behavior: Each output is decoded in parallel from its specified instruction bits, independent of opcode.
Coverage gap: Routing of instruction bit instr(12) to imm_u(12) and imm_j(12), with the other immediate outputs reflecting their specified mappings.
Prerequisites: None; the existing instr(31)-only stimulus already demonstrates that all five outputs are publicly observable.
New factor: Routing of instr(12).
Stimulus: Drive an instruction with only instr(12) set and compare all five outputs with the reference mapping.
Support/witness path: 
Public observations: imm_u reflects instr(12) at imm_u(12).; imm_j reflects instr(12) at imm_j(12).; All five immediate outputs match their specified mappings.
Forbidden: Do not inspect internal signals or require hierarchy access.; Do not use an illegal or malformed instruction encoding as a required witness.

## Publica — incremento 2

Behavior: The source bit for the I-immediate low bit appears as the low bit of imm_i.
Coverage gap: Positive nonzero I-immediate routing, specifically the least-significant encoded I-immediate bit.
Prerequisites: none
New factor: I-immediate low-bit routing
Stimulus: Use a legal ADDI with x0 as both destination and base and a positive immediate of one.
Support/witness path: None; the immediate is directly observable on imm_i.
Public observations: imm_i represents positive one.
Forbidden: Do not inspect implementation internals.; Do not use an illegal or malformed instruction encoding.; Do not count incidental effects on other immediate outputs as additional coverage.

## Publica — incremento 3

Behavior: An I-type immediate with every encoded immediate bit set produces an I immediate of negative one.
Coverage gap: The I-immediate all-encoded-bits-set edge case, which must decode to negative one.
Prerequisites: The smoke case witnesses I sign extension when the instruction sign bit is set.; The approved ADDI case witnesses routing of the I-immediate low bit.
New factor: I-immediate all-ones endpoint decoding
Stimulus: Use a legal I-type arithmetic instruction whose encoded immediate has all bits set.
Support/witness path: 
Public observations: Observe imm_i as negative one through the declared output port.
Forbidden: Do not require or inspect implementation internals.; Do not count this case as evidence for S, B, or J all-ones endpoints, complete bit routing, or opcode independence.

## Publica — incremento 4

Behavior: The S immediate places instr(7) in imm_s(0).
Coverage gap: S-immediate low-bit routing: instruction bit 7 must map to imm_s bit 0.
Prerequisites: The passing suite already demonstrates combinational observation of immediate outputs.; A legal RV32I store can encode the S-immediate low bit.
New factor: S-immediate low-bit routing.
Stimulus: Use a legal store instruction with only the lowest S-immediate bit set among its immediate bits.
Support/witness path: 
Public observations: Observe through the public imm_s port that the resulting immediate is positive one.
Forbidden: Do not require implementation internals.; Do not claim opcode independence or additional immediate-field coverage from this case.; Do not use illegal or malformed instruction encodings.


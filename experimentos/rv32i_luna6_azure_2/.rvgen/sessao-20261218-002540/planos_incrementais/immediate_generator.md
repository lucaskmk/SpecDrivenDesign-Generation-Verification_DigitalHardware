## Publica — incremento 1

Behavior: The all-zero input yields zero for each immediate output.
Coverage gap: All-zero instruction produces zero on all five outputs.
Prerequisites: none
New factor: All-zero input baseline.
Stimulus: Apply an all-zero instruction input.
Support/witness path: 
Public observations: Observe imm_i, imm_s, imm_b, imm_u, and imm_j; each must be zero.
Forbidden: Do not require internal signals or hierarchy access.; Do not introduce clock, reset, or stateful setup.

## Publica — incremento 2

Behavior: The low 12 bits of imm_u remain zero when the U-immediate payload is nonzero.
Coverage gap: U-immediate low-bit alignment for a nonzero upper-immediate payload
Prerequisites: none
New factor: U-immediate alignment
Stimulus: Use a legal LUI instruction carrying a nonzero upper-immediate payload.
Support/witness path: None; observe imm_u directly.
Public observations: Check that imm_u bits 11 through 0 are zero.
Forbidden: Do not require implementation internals.; Do not assert unrelated immediate outputs.; Do not use an illegal or malformed instruction encoding.

## Publica — incremento 3

Behavior: The U-immediate upper field is routed to the corresponding output bits.
Coverage gap: U-immediate upper-field routing from instr[31:12] to imm_u[31:12].
Prerequisites: None; this behavior is directly observable through the declared instr and imm_u ports.
New factor: U upper-field routing
Stimulus: Use a legal LUI source with a non-symmetric upper immediate, so its upper-field routing is observable.
Support/witness path: 
Public observations: Observe imm_u and compare its upper field with the LUI upper immediate in the source.
Forbidden: Do not inspect implementation internals.; Do not use reserved, illegal, unallocated, or malformed instruction encodings.; Do not assert unrelated immediate formats as newly covered by this case.

## Publica — incremento 4

Behavior: The I immediate's source bits are placed in imm_i[11:0] and zero-extended when instr[31] is clear.
Coverage gap: I-immediate payload routing for a positive, non-symmetric immediate
Prerequisites: none
New factor: Positive I-immediate payload routing
Stimulus: Use a legal ADDI instruction with a positive, non-symmetric 12-bit immediate.
Support/witness path: None; imm_i is directly observable from the instruction input.
Public observations: Observe imm_i and compare it with the sign-extended I immediate.
Forbidden: Do not inspect implementation internals.; Do not use illegal or malformed instruction encodings.; Do not claim opcode independence or exhaustive bit-routing coverage from this case.


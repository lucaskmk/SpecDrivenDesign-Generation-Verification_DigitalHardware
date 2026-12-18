## Publica — incremento 1

Behavior: All five outputs are zero for the zero instruction.
Coverage gap: The zero instruction producing zero on all five immediate outputs.
Prerequisites: none
New factor: Zero-instruction behavior.
Stimulus: A zero instruction input.
Support/witness path: None; no support sequence is needed.
Public observations: Observe imm_i, imm_s, imm_b, imm_u, and imm_j, each equal to zero.
Forbidden: Do not require internal signals or hierarchy access.; Do not require exhaustive opcode or bit enumeration.

## Publica — incremento 2

Behavior: The least-significant I-immediate source bit is routed to imm_i(0).
Coverage gap: I-immediate least-significant payload-bit routing from instr(20) to imm_i(0)
Prerequisites: The zero-input baseline and I-immediate sign-extension behavior already have public-port witnesses.
New factor: I-immediate least-significant payload-bit routing
Stimulus: Use a legal I-type arithmetic instruction whose immediate has only its least-significant bit set.
Support/witness path: None; this behavior is directly observable with a combinational input and output.
Public observations: Observe that imm_i(0) is set.
Forbidden: Do not inspect internals, use an illegal or malformed instruction encoding, enumerate other immediate bits, or claim coverage of other immediate formats.

## Publica — incremento 3

Behavior: A U-type immediate with its top payload bit set is not sign-extended.
Coverage gap: U-immediate payload is copied into bits 31:12 without sign extension
Prerequisites: The zero-instruction baseline and combinational public-port observation already have passing witnesses. No additional prerequisite is needed.
New factor: U-immediate non-sign-extension
Stimulus: Use a legal LUI instruction whose U-immediate payload has only its top bit set.
Support/witness path: None required; the LUI instruction directly exposes the behavior through the public imm_u output.
Public observations: After the input settles, observe that imm_u has its top bit set while the next-highest bit remains clear, distinguishing the copied U payload from sign extension.
Forbidden: Do not use illegal or reserved encodings, inspect internal signals, or claim coverage of other immediate formats from this case.

## Publica — incremento 4

Behavior: The least-significant S-immediate source bit contributes to imm_s bit zero.
Coverage gap: S-immediate low-bit routing from instr(7) to imm_s(0)
Prerequisites: The zero-input baseline has a passing public-port witness.; A combinational input-to-output observation has passing public-port witnesses.
New factor: S-immediate low-bit routing
Stimulus: Use a legal SB store with a positive one-byte offset and zero base register, so the S-immediate has only its least-significant payload bit set.
Support/witness path: 
Public observations: After the input settles, imm_s equals the positive one-byte offset.
Forbidden: Do not inspect implementation internals.; Do not use an illegal, reserved, unallocated, or malformed instruction encoding.; Do not require exhaustive routing enumeration or assert unrelated output behavior.


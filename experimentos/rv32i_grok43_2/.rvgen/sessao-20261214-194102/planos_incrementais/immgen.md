## Publica — incremento 1

Behavior: upper bits of imm flip exactly when sign bit changes
Coverage gap: sign-bit variation for I-type
Prerequisites: basic I-type extraction with sign bit 0 already witnessed
New factor: sign extension from instr[31]
Stimulus: I-type instruction differing only in sign bit from existing witness
Support/witness path: none
Public observations: imm upper bits match sign bit of instr[31]
Forbidden: any other imm_type; B/J LSB forcing; undefined imm_type


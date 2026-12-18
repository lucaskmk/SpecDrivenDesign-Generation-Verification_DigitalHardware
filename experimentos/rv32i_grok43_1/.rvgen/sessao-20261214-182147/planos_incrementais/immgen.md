## Publica — incremento 1

Behavior: sign-extended S immediate from instr bits
Coverage gap: S-format immediate generation
Prerequisites: I-type immediate extraction already witnessed
New factor: S-type bit routing from instr
Stimulus: S immediate construction with sign bit set using distinguishable instr differing only in S fields
Support/witness path: none required
Public observations: imm equals expected sign-extended S value on public port
Forbidden: any other imm_type or repeated I-type literal variation

## Publica — incremento 2

Behavior: imm_type outside {000,001,010,011,100} drives imm to 0x00000000 regardless of instr
Coverage gap: undefined imm_type forcing zero immediate
Prerequisites: none (combinational, direct port observation)
New factor: invalid control code selection
Stimulus: apply one undefined imm_type value together with a non-zero instr value
Support/witness path: none required
Public observations: imm equals 0x00000000
Forbidden: any defined imm_type; zero instr; internal signals

## Publica — incremento 3

Behavior: drives imm to 0x00000000 for imm_type outside defined set
Coverage gap: second undefined imm_type value
Prerequisites: one undefined imm_type already witnessed to produce zero
New factor: different undefined control code
Stimulus: non-zero instruction word presented with undefined imm_type 110
Support/witness path: none
Public observations: imm equals 0x00000000
Forbidden: any defined imm_type; calculation of instruction bits; multiple formats

## Publica — incremento 4

Behavior: drives imm to 0x00000000
Coverage gap: undefined imm_type 0b111 forcing zero immediate
Prerequisites: prior undefined-type tests for 0b101 and 0b110
New factor: final undefined control code
Stimulus: undefined imm_type 0b111 supplied with non-zero instr
Support/witness path: 
Public observations: imm equals 0x00000000
Forbidden: any defined imm_type or new format


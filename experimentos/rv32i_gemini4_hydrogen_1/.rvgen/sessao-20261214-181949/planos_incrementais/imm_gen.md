## Publica — incremento 1

Behavior: For every single-bit position in the instruction input, activating that bit in isolation under both a zero background and an all-ones background routes exclusively to the specified target bit positions and sign-extension regions of imm_i, imm_s, imm_b, imm_u, and imm_j while keeping non-participating outputs and constant-zero positions unchanged.
Coverage gap: Single-bit routing and slice-order verification across all instruction bit positions for all five immediate outputs
Prerequisites: Basic combinational evaluation from the instruction input port to a declared immediate output port, witnessed by test_imm_gen_smoke
New factor: Individual bit-level slice routing from each instruction bit position across all five immediate output ports
Stimulus: A single-bit sweep activating one instruction bit position at a time across the full instruction width over a zero background, paired with a complementary single-bit sweep clearing one instruction bit position at a time over an all-ones background.
Support/witness path: Direct combinational observation of declared output ports imm_i, imm_s, imm_b, imm_u, and imm_j driven by declared input port instr
Public observations: Opcode bit positions leave all five immediate output ports invariant; Shared bit positions route simultaneously to their distinct format-specific target bits on imm_i, imm_s, imm_b, imm_u, and imm_j without affecting non-participating formats; The instruction sign-bit position propagates throughout the sign-extension regions of imm_i, imm_s, imm_b, and imm_j while modifying only the top bit of imm_u; The least significant bit of imm_b and imm_j and the lower twelve bits of imm_u remain constant zero throughout every single-bit stimulus
Forbidden: Inspecting internal VHDL signals or non-declared hierarchy; Driving or waiting on clock or reset ports; Omitting any of the five declared output ports or omitting either the zero-background or ones-background single-bit sweep

## Publica — incremento 2

Behavior: Toggling the sign bit instr(31) over a fixed asymmetric multi-bit payload flips the sign bit and sign-extension region of imm_i, imm_s, imm_b, and imm_j while preserving all lower payload bits and forced-zero LSBs, and flips only bit 31 of imm_u.
Coverage gap: Sign-extension polarity with asymmetric multi-bit payloads across all five immediate formats
Prerequisites: Single-bit routing and slice-order verification across all 32 instruction bits; Boundary extremes and forced-zero bit positions
New factor: Sign-bit polarity toggle over fixed asymmetric multi-bit immediate payloads
Stimulus: Legal RV32I instructions from I-type, S-type, B-type, U-type, and J-type classes carrying non-palindromic multi-bit immediate payloads, comparing positive sign-bit polarity against negative sign-bit polarity while holding the remaining payload bits constant.
Support/witness path: Direct combinational observation of all five immediate output ports from legal instruction inputs without an external support sequence.
Public observations: imm_i; imm_s; imm_b; imm_u; imm_j
Forbidden: Using reserved, illegal, or unallocated instruction encodings; Inspecting internal architecture signals; Repeating uniform all-zero or all-one payload backgrounds from the walking-bit sweep


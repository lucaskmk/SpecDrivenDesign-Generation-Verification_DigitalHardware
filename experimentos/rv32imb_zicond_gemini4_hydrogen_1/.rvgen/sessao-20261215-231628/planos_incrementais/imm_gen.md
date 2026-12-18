## Publica — incremento 1

Behavior: Combinational bit-index routing and constant-zero masking from every bit position of instr to all five immediate outputs (imm_i, imm_s, imm_b, imm_u, imm_j), verifying both active-high bit propagation from an all-zero baseline and active-low bit propagation from an all-one baseline
Coverage gap: Single-bit localization across all 32 instruction bit positions (walking-1 and walking-0) for bit-index routing, constant-zero masks, and sign-bit fanout across imm_i, imm_s, imm_b, imm_u, and imm_j
Prerequisites: Basic combinational I-type immediate output extraction on imm_i (witnessed by test_imm_gen_smoke)
New factor: Single-bit localization across all instruction bit positions
Stimulus: Drive single-bit walking-one patterns against an all-zero baseline across every bit position of the instruction input, then drive single-bit walking-zero patterns against an all-one baseline across every bit position, allowing combinational settling after each input change.
Support/witness path: None required; all five immediate outputs (imm_i, imm_s, imm_b, imm_u, imm_j) are directly observable on the public ports.
Public observations: Observe imm_i, imm_s, imm_b, imm_u, and imm_j for every bit position to verify exact single-bit routing, zero response from opcode bits, constant-zero parity and lower U-type bits, and full-width sign extension from the most significant instruction bit.
Forbidden: Do not access internal signals or hierarchy; do not assume clock or reset ports; do not combine multi-bit asymmetric format patterns into this case.

## Publica — incremento 1

Behavior: Every bit of the 32-bit instruction input must route exclusively to the bit positions defined for each of the five immediate formats (I, S, B, U, J), sign-extending from the most significant instruction bit where required, keeping opcode bits masked, keeping bit zero of B/J immediates cleared, and keeping the lower twelve bits of the U immediate cleared, with no bit stuck or spuriously coupled to adjacent bits.
Coverage gap: Single-bit localization across all thirty-two instruction bit positions for all five immediate outputs (imm_i, imm_s, imm_b, imm_u, imm_j), including walking-1 and walking-0 isolation and constant-zero masks.
Prerequisites: Basic combinational instruction-to-immediate driving and observation on imm_gen is already witnessed by the passing smoke test.
New factor: Single-bit localization across all thirty-two instruction bit positions
Stimulus: A scenario class that sweeps single-bit localized instruction inputs across every bit position from least significant to most significant, first asserting one bit at a time over an all-zero baseline and then clearing one bit at a time over an all-ones baseline.
Support/witness path: Direct combinational observation through the public ports: drive the instruction input port and observe all five immediate output ports after combinational settling, with no support sequence required.
Public observations: On all five output ports (imm_i, imm_s, imm_b, imm_u, imm_j), verify the exact active or cleared bit positions expected for each input bit index, confirming that unaffected outputs and masked constant-zero bit positions remain unchanged.
Forbidden: Do not access internal DUT signals or hierarchy; do not combine multiple non-uniform asymmetric fields across formats in this case; do not invent clock or reset ports; do not test unallocated or illegal encoding assumptions.

## Publica — incremento 1

Behavior: Every individual bit position of instr must route exclusively to its specified bit positions across imm_i, imm_s, imm_b, imm_u, and imm_j, with bits six down to zero producing no effect, sign bit thirty-one fanning out only to the designated sign-extension ranges, and constant-zero positions remaining cleared.
Coverage gap: Single-bit localization across all thirty-two instruction bit positions onto all five immediate outputs (imm_i, imm_s, imm_b, imm_u, imm_j), including opcode-bit masking and constant-zero output positions.
Prerequisites: Basic combinational immediate evaluation on declared ports (witnessed on imm_i in the current smoke case).
New factor: Single-bit localization across all thirty-two instruction bit positions
Stimulus: Single-bit perturbation scenario class applied combinationally to instr: walking-one patterns isolating each bit position from zero to thirty-one against an all-zero baseline, paired with walking-zero patterns isolating each bit position from zero to thirty-one against an all-one baseline.
Support/witness path: Direct combinational observation through the public instruction input port and the five public immediate output ports without any auxiliary support sequence.
Public observations: All five immediate output ports (imm_i, imm_s, imm_b, imm_u, imm_j) reflect zero change when bits six down to zero of instr toggle.; Each instruction bit from seven through thirty affects only its designated bit indices in the target immediate output ports while leaving unmapped immediate outputs at the baseline pattern.; Instruction bit thirty-one drives the upper sign-extension bit slices of imm_i, imm_s, imm_b, and imm_j while affecting only bit thirty-one of imm_u.; Bit zero of imm_b, bit zero of imm_j, and bits eleven down to zero of imm_u remain zero across every single-bit stimulus.
Forbidden: Accessing internal architecture signals or non-declared ports.; Assuming sequential timing, prior state, or synchronous storage.; Combining multiple asymmetric multi-bit fields that belong to format-separation testing.; Leaving any of the five immediate output ports unchecked during single-bit localization.

## Publica — incremento 2

Behavior: Each immediate output independently extracts and packs its designated RV32I bit slices concurrently from instr without cross-format leakage, so overlapping or swapped bit positions carrying distinct multi-bit patterns produce distinct format-specific values on imm_i, imm_s, imm_b, imm_u, and imm_j.
Coverage gap: Format separation under asymmetric multi-bit field values across overlapping and permuted immediate bit slices (Strategy item 2: I vs S low slices, S vs B sign and bit-7 swap, and U vs J high/middle bit permutation).
Prerequisites: Single-bit localization (walking-1 and walking-0 across instr bits 31 down to 7), opcode bits 6 down to 0 independence, and constant zero-mask invariants on imm_b(0), imm_j(0), and imm_u(11 downto 0) already pass in the current suite.
New factor: Asymmetric multi-bit field separation across overlapping immediate formats
Stimulus: Drive legal RV32I instructions assembled from source whose fields carry unequal, non-uniform multi-bit patterns: instructions that populate the second source-register slice while clearing the destination-register slice and vice versa with a zero sign bit; instructions with opposite sign-bit and bit-7 polarities; and an instruction carrying simultaneous non-uniform multi-bit values across the upper immediate, bit-20, and middle immediate slices.
Support/witness path: Direct combinational observation on public ports: drive instr directly with each assembled instruction word and observe imm_i, imm_s, imm_b, imm_u, and imm_j directly without any prior state or support sequence.
Public observations: Assert that imm_i tracks the upper source-register slice while imm_s tracks the destination-register slice; that imm_s places the sign bit at bit 11 and bit 7 at bit 0 while imm_b places bit 7 at bit 11, the sign bit at bit 12 and above, and zero at bit 0; and that imm_u preserves the upper 20 bits with twelve lower zeros while imm_j permutes bit 20 to bit 11, middle bits to bits 19 down to 12, upper-middle bits to bits 10 down to 1, and zero to bit 0.
Forbidden: Do not use illegal, reserved, or unallocated encodings not accepted by assemble_rv32imb_zicond; do not make toggling the sign bit on a fixed non-uniform pattern the focal variable (reserved for the next case); do not repeat single-bit walking patterns; do not reference internal signals.

## Publica — incremento 3

Behavior: Toggling only the most significant bit of a legal instruction with fixed non-uniform lower fields flips all sign-extension bits of imm_i, imm_s, imm_b, and imm_j without altering their lower fields, and flips only bit 31 of imm_u without propagating sign bits into imm_u(30 downto 0).
Coverage gap: Sign-extension polarity and U-type non-extension when toggling only the instruction sign bit over fixed non-uniform lower fields
Prerequisites: Single-bit localization across all instruction bit positions (walking-1 and walking-0 baselines); Asymmetric format separation across I, S, B, U, and J bit slices
New factor: sign-bit polarity isolation over fixed non-uniform fields
Stimulus: A pair of legal RV32I instructions that share identical non-uniform bit patterns across all lower fields and differ solely in whether the instruction sign bit is cleared or set, applied back-to-back to the instruction input port.
Support/witness path: Direct combinational observation on the declared public ports imm_i, imm_s, imm_b, imm_u, and imm_j; no sequential support path is required.
Public observations: imm_i upper sign-extension bits flip between all-zeros and all-ones while its lower 11 bits remain identical between the pair; imm_s upper sign-extension bits flip between all-zeros and all-ones while its lower 11 bits remain identical between the pair; imm_b upper sign-extension bits flip between all-zeros and all-ones while its lower 12 bits remain identical between the pair; imm_j upper sign-extension bits flip between all-zeros and all-ones while its lower 20 bits remain identical between the pair; imm_u flips only its most significant bit while bits 30 down to 0 remain identical between the pair
Forbidden: Do not use illegal, reserved, or unallocated instruction encodings; Do not vary any lower instruction field bits between the positive and negative polarity pair; Do not reference internal signals, clock edges, or undeclared ports


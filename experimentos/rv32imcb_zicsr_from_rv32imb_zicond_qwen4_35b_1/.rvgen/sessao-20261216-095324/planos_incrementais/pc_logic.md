## Publica — incremento 6

Behavior: pc_seq selects the 16-bit compressed increment (+2) instead of the 32-bit increment (+4), driven solely by is_compr, and remains independent of pc_src, imm_i, imm_b, imm_j, rs1_data, trap, trap_vec, mepc, and mret.
Coverage gap: Class A2 — compressed sequential step: the always-on successor output must equal pc + 2 when is_compr = '1'. Only the is_compr = '0' pc + 4 transformation currently has a concrete public-port witness; the compressed increment is an explicitly declared edge case with no evidence.
Prerequisites: A1 (pc_seq = pc + 4 for is_compr = '0') and the sequential route (pc_src = sequential, trap = '0', mret = '0') are already witnessed through the declared pc_seq and next_pc ports by the existing sequential-path test.
New factor: is_compr = '1'
Stimulus: Hold the distinguishing input set with the selector at the sequential code and all override inputs inactive; assert the compressed-instruction indicator while pc is held at a known even address. The always-on successor output is the focal observation.
Support/witness path: The existing sequential-path witness establishes pc_seq and the sequential route; this case reuses that support and varies only is_compr.
Public observations: pc_seq equals pc + 2 (modulo 2^32) for the driven pc; on the sequential route next_pc equals pc_seq.
Forbidden: Do not observe pc_plus4 or any port not declared in the normative interface; do not vary pc_src, trap, mret, or immediates beyond the support set; do not require internal signals.

## Publica — incremento 7

Behavior: On the JALR route the target is (rs1_data + imm_i) modulo 2^32 with bit 0 unconditionally forced to 0, while bits [31:1] pass through unchanged (bit 1 is never cleared).
Coverage gap: Class C — JALR bit-0 clearing: the existing JALR-route witness drives an even sum so the mandatory bit-0 mask is a no-op; the mask transformation itself (odd sum -> LSB cleared, bit 1 preserved) has no public-port witness.
Prerequisites: The JALR selector route (Class B4) already has a passing public-port witness; the always-on pc_seq observable is already witnessed for both instruction widths.
New factor: Bit-0 mask transformation applied to the JALR target sum.
Stimulus: A scenario class in which the JALR selector code is active, no higher-priority override is asserted, and the arithmetic sum of the register operand and the immediate operand is odd, so the bit-0 clearing produces a target that differs from the raw sum by exactly one bit.
Support/witness path: None beyond the already-witnessed JALR route; the focal behavior is directly observable on next_pc in a single combinational evaluation.
Public observations: next_pc equals the sum of the register operand and the immediate operand with bit 0 forced to zero; every higher bit, in particular bit 1, is preserved unchanged. pc_seq remains the always-on sequential successor for the driven pc and instruction width.
Forbidden: Do not drive an even sum (the mask would be a no-op and the transformation would not be witnessed). Do not clear or expect clearing of bit 1. Do not require implementation internals. Do not select reserved, illegal, or malformed encodings.

## Publica — incremento 8

Behavior: MRET level-sensitive override selects mepc as the next-PC target, passed through unmodified, when trap is inactive.
Coverage gap: Class H — MRET passthrough: no public-port witness that with trap='0' and mret='1' next_pc routes to mepc verbatim, overriding the sequential route and every pc_src code.
Prerequisites: Distinguishing input set S established; sequential route (pc_src="00") witnessed (Class B1); pc_seq transformation for both instruction widths witnessed (Class A1/A2).
New factor: MRET override (mret='1' selects mepc).
Stimulus: Drive the distinguishing input set with trap inactive, mret active, mepc set to a value distinct from all other candidate targets, pc_src at the sequential code, and hostile operands on every non-selected path. Observe next_pc and the always-on pc_seq.
Support/witness path: Sequential route and pc_seq transformation are already witnessed; reuse them as support to establish that MRET overrides the sequential route without re-covering those behaviors.
Public observations: next_pc equals mepc verbatim with no bit masking on this path; pc_seq remains the sequential successor for the driven pc and is_compr, unaffected by the MRET override.
Forbidden: Do not require implementation internals; do not combine with trap (separate, higher-complexity case); do not mask mepc; do not count the sequential route as newly covered.

## Publica — incremento 9

Behavior: When trap is asserted, next_pc must equal the trap vector with bits [1:0] forced to zero, regardless of the values on pc_src, mret, is_compr, imm_i, imm_b, imm_j, rs1_data, or mepc. The always-on pc_seq output must remain the sequential successor (pc+4 or pc+2 per is_compr) and must not be corrupted by the trap assertion.
Coverage gap: Class G — synchronous trap override: the highest-priority next-PC selection path (trap='1' routes next_pc to trap_vec(31:2) & "00", overriding mret, all pc_src codes, and all operand values) has no public-port witness in the accumulated suite.
Prerequisites: Sequential route (pc_src="00", Class B1), taken-branch route (pc_src="01", Class B2), JALR route (pc_src="11", Class B4), and MRET level-sensitive override (Class H) all have passing witnesses. The trap path is a higher-priority override that can be exercised by varying only the trap input from the already-witnessed MRET or sequential stimulus.
New factor: Trap override (level-sensitive highest-priority selection of the masked trap-vector target).
Stimulus: A scenario class in which the trap input is asserted while every other control and operand input holds a value that would produce a distinct alternative target if trap were inactive (hostile pc_src code, active mret, non-zero immediates, non-zero rs1_data, non-zero mepc). The trap vector is chosen so that its low two bits are non-zero, making the mandatory bits-[1:0]-to-zero masking observable. Both instruction widths (is_compr='0' and is_compr='1') are exercised to confirm pc_seq invariance under trap.
Support/witness path: The MRET override case (lote-003) already establishes that a level-sensitive override can replace the sequential-route target. The trap case extends this pattern to the higher-priority trap path by varying only the trap input from inactive to active on top of the same stimulus structure. The sequential-route witness (smoke test, anterior-lote-001) provides the baseline next_pc value that trap must replace.
Public observations: next_pc equals trap_vec(31:2) concatenated with "00" (bits [1:0] forced to zero, bits [31:2] copied unchanged). pc_seq equals pc+4 when is_compr='0' or pc+2 when is_compr='1', unchanged by the trap assertion. The observed next_pc must differ from every alternative target that the hostile operands would produce on non-trap paths, confirming the override actually took effect.
Forbidden: Do not use a trap vector already aligned to a 4-byte boundary (the bits-[1:0] masking would be a no-op and the transformation would not be witnessed). Do not make trap-vs-mret the sole focal behavior (that would combine two override classes into one case; the MRET-vs-trap priority is already implied by the trap-overrides-everything contract and can be a secondary assertion, not the focal behavior). Do not require implementation internals or test the trap path with trap inactive as the focal behavior (that would repeat the existing MRET or sequential causal relation).


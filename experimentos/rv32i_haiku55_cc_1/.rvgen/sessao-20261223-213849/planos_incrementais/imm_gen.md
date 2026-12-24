## Publica — incremento 1

Behavior: For a reserved imm_sel code, imm is zero regardless of the instruction word.
Coverage gap: Reserved imm_sel codes must yield an all-zero imm. No passing case covers this behavior yet.
Prerequisites: The existing I-type all-ones case passes, so the same instruction word is known to produce a nonzero imm under a valid selector.; Valid selector routing for the I-type format is already witnessed by the current suite.
New factor: Reserved selector applied to the instruction word already used by the passing I-type case.
Stimulus: Hold the instruction word from the existing I-type all-ones witness unchanged. Change only the selector from the valid I-type code to a reserved code, then observe imm after the combinational settle delay.
Support/witness path: test_imm_gen.py::test_imm_gen_i_type_sign_extension (establishes that this instruction word yields a nonzero imm under the I-type selector)
Public observations: imm after the selector changes to a reserved code, with instr unchanged
Forbidden: Do not add a second reserved code or a second instruction word in this case; the reserved-selector class needs only one witness here.; Do not count the I-type sign-extension behavior as newly covered; it is support only.; Do not inspect internal signals, the opcode, or any CPU port.; Do not write binary or hex literals, instruction words, or Cocotb steps in the stimulus description.; Do not select reserved or malformed instruction encodings as a coverage gap.

## Publica — incremento 2

Behavior: For imm_sel selecting the U-type format, imm takes instr[31:12] into imm[31:12] and forces imm[11:0] to zero, with no sign extension even when instr[31] is set.
Coverage gap: U-type immediate: sign bit of instr[31] is not replicated into bits 31:12 of imm, and bits 11:0 are forced to zero (no sign extension for the U format).
Prerequisites: The current passing suite already witnesses the I-type sign-extension path and the reserved-selector result. The U-type selector code is a valid, independent selector and needs no prior state. No other format is required as a prerequisite.
New factor: U-type non-sign-extension of a set instr[31].
Stimulus: Component-level: drive instr with its sign bit set and all remaining bits of the upper field (instr[30:12]) clear, and drive imm_sel with the U-type selector code. Hold these inputs and wait one short combinational settle delay. No clock or reset is involved.
Support/witness path: none
Public observations: Read imm only. Expected imm equals the upper 20 bits of the U-type field placed in imm[31:12], with imm[11:0] equal to zero. Bits 31:12 must reflect only the instruction's own bit 31 as the top bit of that field, and no other replicated bits. Any replication of the sign bit into bits 11:0 or any non-zero low bits is a failure.
Forbidden: Do not drive or observe any internal signal or hierarchy. Do not add clock, reset, or extra ports. Do not use reserved, illegal, or unallocated instruction encodings. Do not state binary words, instruction words, hex literals, Python, Cocotb calls, clock edges, or test steps in the case description. Do not combine this case with other format sweeps, sign-extension sweeps, or field-bit toggles.

## Publica — incremento 3

Behavior: For imm_sel I-type, the single I-field source bit instr[20] maps to imm bit 0, and every other imm bit is 0.
Coverage gap: Field-to-destination mapping for I-type at the lowest source bit: instr[20] to imm[0], with no sign replication and no other output bit set.
Prerequisites: I-type selector behavior is witnessed by test_imm_gen_i_type_sign_extension (smoke).; Combinational read after an input change is witnessed by the existing I-type and reserved-selector tests.
New factor: Lowest-order I-type source bit mapping (instr[20] to imm[0]).
Stimulus: Drive instr as a legal I-type instruction whose only set bit within the I-immediate field is the bit that maps to the lowest immediate bit, with all other instr bits clear. Drive imm_sel to the I-type code. Settle without a clock edge and read imm.
Support/witness path: test_imm_gen.py::test_imm_gen_i_type_sign_extension
Public observations: imm equals the value with only bit 0 set.; No upper bits are set, so no sign replication occurs.
Forbidden: Setting instr[31] or any other I-field bit alongside instr[20].; Using a negative immediate or the all-ones I field.; Using S, B, U, J, or reserved selectors.; Using reserved or illegal instruction encodings.; Reading or writing internal signals or hierarchy.; Adding a clock, reset, or any port not in the entity.; Repeating the all-ones I-type sign-extension relation.

## Publica — incremento 4

Behavior: With imm_sel selecting S-type, imm[0] equals instr[7], and no other imm bit is set when the I-field of the same word is clear.
Coverage gap: S-type field-to-destination mapping: the source bit instr[7] must drive destination imm[0] under selector "001". No passing witness exercises the S selector at all.
Prerequisites: I-type lowest-bit mapping passes (lote-003-caso-01.py), so the public read-after-settle method is established.; The assembler produces a legal addi word whose rd field has its lowest bit set and whose I-field is zero, so the S-type result is distinguishable from the I-type result for that word.
New factor: S-type source bit instr[7] mapped to destination imm[0] under the S selector.
Stimulus: Use a legal addi word whose destination register number is odd and whose immediate is zero, so instr[7] is set and the I-field is clear. Drive imm_sel with the S-type code, settle, and read imm. Vary only the selector relative to the existing I-type case.
Support/witness path: lote-003-caso-01.py
Public observations: imm equals the value with only bit 0 set after the combinational settle delay.; No bits 31:1 of imm are set, which distinguishes S-type routing from I-type, U-type, B-type and J-type outputs for this word.
Forbidden: Do not use clock edges, reset, or internal signals.; Do not add sign-extension, positive-maximum, or reserved-selector checks to this case.; Do not combine this with B-type or J-type stimulus.; Do not count the I-type baseline as newly covered S-type evidence.; Do not select reserved or unallocated encodings.


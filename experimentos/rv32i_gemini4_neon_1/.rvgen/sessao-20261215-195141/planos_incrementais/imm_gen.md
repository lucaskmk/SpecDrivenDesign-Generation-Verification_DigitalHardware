## Publica — incremento 1

Behavior: Selecting any of the eight imm_sel encodings routes the corresponding RV32I immediate format slices from instr onto imm for I-type, S-type, B-type, U-type, and J-type, and drives zero onto imm for every reserved selector encoding.
Coverage gap: Format selector routing for S-type, B-type, U-type, J-type, and reserved imm_sel encodings has no public-port witness; the current suite exercises only the I-type selector encoding.
Prerequisites: Combinational I-type immediate extraction with negative sign extension is already witnessed on public ports by test_imm_gen_i_type_smoke.
New factor: Format selector routing across all imm_sel encodings
Stimulus: A fixed negative-sign instruction word whose bit fields are pairwise distinct across all immediate slice positions, evaluated while sweeping imm_sel across I-type, S-type, B-type, U-type, J-type, and every reserved selector encoding.
Support/witness path: Directly observable on public output port imm from public input ports instr and imm_sel after combinational settling; no multi-step support sequence is needed because imm_gen is purely combinational and stateless.
Public observations: For each active imm_sel format, imm equals the exact reconstructed immediate for that format from the fixed instruction word (with sign extension for I-type, S-type, B-type, and J-type, forced zero least-significant bit for B-type and J-type, and zero-padded lower bits without sign extension for U-type); for every reserved imm_sel encoding, imm equals zero.
Forbidden: Do not access internal signals or hierarchy, do not assume undeclared clock or reset ports, do not combine sign-polarity flipping, per-bit walking-one sweeps, ignored-bit masking, or boundary-extreme sweeps into this case, and do not remove or weaken the existing smoke test.

## Publica — incremento 2

Behavior: Combinational immediate extraction when the instruction sign bit is cleared, verifying zero-filled sign extension on I-, S-, B-, and J-type formats, verbatim upper-bit extraction with zero-padded lower bits on U-type, and zero output on reserved imm_sel encodings.
Coverage gap: Sign-bit polarity isolation with a cleared sign bit across all imm_sel format classes: existing passing tests only drive instructions with a negative sign bit, leaving zero-filled upper sign extension for I-, S-, B-, and J-type formats and positive U-type extraction without a public-port witness.
Prerequisites: test_imm_gen_i_type_smoke: combinational I-type extraction on public ports; test_imm_gen_selector_routing: negative-polarity format routing across all active and reserved imm_sel encodings
New factor: Cleared sign-bit polarity zero extension across immediate format classes
Stimulus: A single legal RV32I instruction with a cleared sign bit and distinguishable non-zero bit patterns across every immediate slice, evaluated across all active and reserved imm_sel format classes.
Support/witness path: Direct combinational observation on public output port imm with no multi-step support sequence required.
Public observations: For I-, S-, B-, and J-type selections on imm_sel, all sign-extended upper bits of imm are zero while each format reconstructs its exact mapped non-sign slices from instr.; For B- and J-type selections, the least significant bit of imm is zero and scrambled non-sign immediate bits appear independently of the cleared sign bit.; For U-type selection, the upper twenty bits of imm match the upper twenty bits of instr with the most significant bit clear and the lower twelve bits equal to zero.; For every reserved imm_sel encoding, imm equals zero.
Forbidden: Inspecting or driving internal signals or non-port attributes of imm_gen.; Using illegal, malformed, or non-RV32I instruction encodings not accepted by assemble_rv32i.; Adding undeclared clock, reset, or enable stimulus.; Bundling sign-extension boundary extremes or non-immediate bit isolation into this case.

## Publica — incremento 3

Behavior: For each active immediate format (I, S, B, U, and J), boundary immediate inputs produce the exact 32-bit two's-complement extremes with proper sign-extension width from bit 31 for signed formats, forced-zero LSB for B and J formats, and verbatim upper twenty bits with forced-zero lower twelve bits and no sign extension for U format.
Coverage gap: Format boundary extreme immediate values across the five active formats (zero, maximum positive, minimum negative / MSB-only, and all-ones immediate proving exact sign-extension boundaries and forced-zero lower bits).
Prerequisites: Active and reserved imm_sel routing with distinguishable bit slices is already witnessed for negative sign polarity (lote-001) and positive sign polarity (lote-002).
New factor: Active-format immediate range boundary extremes
Stimulus: For each active immediate format (I, S, B, U, and J), drive legal RV32I instructions whose immediate field exercises the four boundary points of that format — zero immediate, maximum positive immediate, minimum negative (or MSB-only for U-type) immediate, and all-ones immediate (with non-zero lower bits for U-type) — paired with the corresponding active format selector.
Support/witness path: Direct combinational observation on public ports instr, imm_sel, and imm; no support sequence is required.
Public observations: Assert exact 32-bit equality on imm at every boundary point: zero produces zero; maximum positive populates all non-sign immediate bits with zero upper extension; minimum negative sign-extends bit 31 across the exact upper bit span for signed formats while U-type preserves bit 31 without downward extension; all-ones immediate produces negative one for I and S, negative two with forced-zero bit 0 for B and J, and all-ones upper twenty bits with forced-zero lower twelve bits for U.
Forbidden: Do not inspect internal signals or hierarchy, do not reference undeclared clock or reset ports, do not use illegal or unallocated instruction encodings outside assemble_rv32i, do not enumerate intermediate values, and do not conflate this case with opcode or non-immediate field isolation sweeps.

## Publica — incremento 4

Behavior: Bits of instr not mapped as immediate sources for the selected active format—including opcode, funct3, and unused register fields—have no effect on imm, so imm depends solely on imm_sel and the active immediate bit slices.
Coverage gap: Isolation of non-immediate instruction bits across the five active immediate formats, specifically verifying that varying opcode, funct3, and unused register fields does not alter imm while active immediate bits and imm_sel remain fixed.
Prerequisites: Combinational routing across all five active immediate formats and reserved selectors; Sign extension and zero extension for both negative and positive sign-bit polarities; Exact boundary immediate extraction across all five active formats
New factor: Invariance of imm under non-immediate field variation
Stimulus: For each of the five active immediate formats, apply pairs of legal RV32I instructions that hold the selected format's immediate bits constant while contrasting non-immediate fields: include zero-immediate legal instructions whose unused register and function fields are maximally populated, and include non-zero-immediate legal instructions that vary opcode, funct3, and unused register fields while preserving the exact same active immediate bit pattern.
Support/witness path: None required; imm_gen is purely combinational and stateless, so each instruction and selector combination is applied directly to the declared inputs and witnessed directly on imm.
Public observations: For each active format when all active immediate bits are zero, imm evaluates to zero even when non-immediate register, function, and opcode fields are populated with ones in legal instructions; For each active format when active immediate bits are held at an identical non-zero pattern, imm remains strictly identical across legal instructions that differ in opcode, funct3, or unused register fields
Forbidden: Illegal, unallocated, or malformed instruction encodings not expressible as legal RV32I assembly; Inspecting internal architecture signals or referencing undeclared ports; Re-testing already-covered selector sweeps or signed boundary extremes without varying non-immediate fields


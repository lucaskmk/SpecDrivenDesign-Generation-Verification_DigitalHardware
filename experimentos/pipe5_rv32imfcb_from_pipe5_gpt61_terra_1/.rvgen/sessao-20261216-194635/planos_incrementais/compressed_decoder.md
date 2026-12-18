## Publica — incremento 1

Behavior: A legal compressed instruction reports its original two-byte length through is_compressed.
Coverage gap: Compressed-length indication for a legal compressed instruction.
Prerequisites: The passing suite already witnesses the canonical expansion of a legal C.ADDI.; The passing suite does not check either status output.
New factor: Compressed-length indication
Stimulus: A legal C.ADDI with a nonzero destination and nonzero immediate, using the same instruction as the passing witness.
Support/witness path: None required; the length indication is directly observable.
Public observations: is_compressed is 1.; illegal is 0.; expanded_instr matches the canonical ADDI expansion.
Forbidden: Inspecting internal signals or requiring a clock or reset.; Treating the already-witnessed C.ADDI expansion as newly covered.; Using reserved, illegal, unallocated, or malformed instruction stimuli.

## Publica — incremento 2

Behavior: An uncompressed instruction passes through unchanged with both flags deasserted.
Coverage gap: Pass-through of a legal uncompressed instruction
Prerequisites: The current suite witnesses the expansion, compressed indication, and legality of one legal C.ADDI.; No uncompressed pass-through witness is present.
New factor: Uncompressed instruction pass-through
Stimulus: A legal uncompressed ADDI whose immediate cannot be represented by C.ADDI.
Support/witness path: None; the behavior is directly observable at the public ports.
Public observations: expanded_instr equals the complete instr_data input.; is_compressed is deasserted.; illegal is deasserted.
Forbidden: Do not use internal signals, a clock, or reset.; Do not use illegal or malformed instruction stimuli.; Do not treat this case as evidence for HINTs, compressed jumps, or other expansion classes.

## Publica — incremento 3

Behavior: A legal C.ADDI with a negative immediate expands to the corresponding signed ADDI.
Coverage gap: Sign extension of a negative C.ADDI immediate
Prerequisites: The passing suite witnesses positive C.ADDI expansion, its compressed and legal flags, and uncompressed ADDI pass-through.
New factor: Negative immediate sign extension
Stimulus: A legal C.ADDI using the same nonzero register as the existing witness and a negative immediate.
Support/witness path: None; the expansion is directly observable through the public ports.
Public observations: Check the complete canonical ADDI expansion, including its sign-extended immediate, and require is_compressed to be asserted and illegal to be deasserted.
Forbidden: Do not use internal signals, malformed encodings, or additional instruction classes.

## Publica — incremento 4

Behavior: A legal compressed instruction produces the same three outputs when the upper input halfword changes.
Coverage gap: Independence of compressed decoding from the upper input halfword.
Prerequisites: The existing positive-immediate compressed ADDI witness checks all three outputs.
New factor: Upper-halfword independence.
Stimulus: The same legal compressed ADDI as the existing witness, followed in the input by a legal compressed NOP.
Support/witness path: Use the existing passing compressed ADDI case as the baseline; no additional support transaction is needed.
Public observations: The expansion equals the existing compressed ADDI expansion.; The compressed indication remains asserted.; The illegal indication remains deasserted.
Forbidden: Do not inspect implementation internals or require a clock or reset.; Do not treat the following compressed NOP as an instruction being decoded or as newly covered behavior.; Do not use reserved, illegal, unallocated, or malformed instruction stimuli.


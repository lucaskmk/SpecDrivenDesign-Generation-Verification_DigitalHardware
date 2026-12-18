## Publica — incremento 1

Behavior: A supported compressed instruction is identified as compressed.
Coverage gap: Compressed-length classification for a supported instruction has no public-port witness.
Prerequisites: The passing smoke test witnesses the canonical output expansion of a legal C.ADDI with a nonzero destination and immediate. It does not observe either classification flag.
New factor: Compressed-length classification
Stimulus: A legal compressed add-immediate instruction matching the existing smoke case.
Support/witness path: None.
Public observations: is_compressed indicates compressed input.
Forbidden: Accessing implementation internals; Treating the existing expansion assertion as evidence for the classification flags; Using reserved, illegal, unallocated, or malformed instruction encodings

## Publica — incremento 2

Behavior: A supported compressed instruction deasserts illegal.
Coverage gap: Legal classification of a supported compressed instruction
Prerequisites: The suite witnesses the canonical expansion of a legal C.ADDI.; The suite witnesses its compressed classification.
New factor: Legal classification
Stimulus: A legal C.ADDI with a nonzero destination and nonzero immediate.
Support/witness path: None; illegal is directly observable.
Public observations: illegal is 0.
Forbidden: Do not use reserved, illegal, unallocated, or malformed instruction stimuli.; Do not inspect internal signals or require a clock or reset.

## Publica — incremento 3

Behavior: Changing the upper half of a compressed instruction fetch window does not affect decoder outputs.
Coverage gap: Independence of compressed decoding from the input upper half.
Prerequisites: A legal C.ADDI expansion and its classification already have public-port witnesses.
New factor: Compressed-input upper-half independence
Stimulus: The already-witnessed C.ADDI followed by a legal compressed instruction that supplies a nonzero upper half of the fetch window.
Support/witness path: Use the existing C.ADDI case with a zero upper half as the baseline; the following instruction supplies context only and is not newly covered.
Public observations: instr_out remains the canonical expansion of the baseline C.ADDI.; is_compressed remains asserted.; illegal remains deasserted.
Forbidden: Access to implementation internals.; Reserved, illegal, unallocated, or malformed instruction stimuli.; Counting the following instruction as newly covered behavior.; Exhaustive enumeration.

## Publica — incremento 4

Behavior: A noncompressed instruction passes through unchanged and is classified as noncompressed and legal by this decoder.
Coverage gap: Pass-through of a legal noncompressed instruction
Prerequisites: No additional behavior is required to observe pass-through.; The current suite witnesses C.ADDI expansion, compressed classification, legality, and upper-half independence for one compressed instruction.; Successive upper-half changes have a public-port witness, but the exhaustive strategy claims do not.
New factor: Noncompressed instruction pass-through
Stimulus: A legal 32-bit ADDI with the same operands and immediate as the already witnessed compressed ADDI, expressed as source accepted by the specified assembler.
Support/witness path: None; the behavior is directly observable through the decoder ports.
Public observations: instr_out equals the complete instr_in value.; is_compressed is 0.; illegal is 0.
Forbidden: Do not use internal signals or state.; Do not use reserved, illegal, unallocated, or malformed instruction encodings.; Do not add unrelated instruction classes or exhaustive enumeration to this case.


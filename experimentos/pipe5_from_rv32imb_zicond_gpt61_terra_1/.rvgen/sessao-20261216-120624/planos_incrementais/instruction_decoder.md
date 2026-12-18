## Publica — incremento 1

Behavior: The rs1_index output reproduces the source field independently of the other instruction fields.
Coverage gap: Independent routing of the rs1 instruction field to rs1_index
Prerequisites: The current suite witnesses the sign-extended negative I immediate for a valid ADDI. It does not check index routing or controls.
New factor: rs1 field routing
Stimulus: Valid ADDI instructions with the same destination and negative immediate, using distinct nonzero source registers.
Support/witness path: None; rs1_index is directly observable.
Public observations: Require rs1_index to match the source field for each instruction. Compare every other output with an independent reference as required by the strategy; do not count those incidental checks as separate coverage.
Forbidden: Do not use internal signals, a clock, or illegal instruction encodings.

## Publica — incremento 2

Behavior: A supported ADDI asserts uses_rs1 even when its rs1 field names x0.
Coverage gap: Source-use control when a semantically used source field names x0.
Prerequisites: The passing suite witnesses ADDI decoding, negative I-immediate reconstruction, and rs1 routing with uses_rs1 asserted for nonzero source indices.
New factor: A used source field names x0.
Stimulus: A valid ADDI naming x0 as its source, with the destination and immediate matching the existing source-routing witness.
Support/witness path: None; the source index and source-use control are directly observable.
Public observations: Compare every output with an independent reference. In particular, rs1_index must identify x0 while uses_rs1 remains asserted.
Forbidden: Do not use internal signals, illegal encodings, additional instruction classes, or additional edge cases in this case.

## Publica — incremento 3

Behavior: A supported ADDI with destination x0 still asserts reg_write.
Coverage gap: Destination-zero write-control behavior for a supported instruction.
Prerequisites: A valid ADDI with a nonzero destination already has a passing all-output witness.; ADDI source-index routing and source-use behavior already have passing witnesses.
New factor: Zero destination register
Stimulus: A valid ADDI matching a previously tested nonzero-source, nonzero-destination case except that its destination is x0.
Support/witness path: None; the behavior is directly observable at the decoder ports.
Public observations: Compare every output with the independent decoder reference.; In particular, rd_index identifies x0 while reg_write remains asserted.
Forbidden: Do not inspect internal signals or require a clock.; Do not use unsupported or malformed instruction encodings.; Do not treat this case as evidence for other untested instruction classes.

## Publica — incremento 4

Behavior: A deasserted valid input suppresses decoder controls and the immediate while preserving the raw register indices.
Coverage gap: Inactive outputs when valid is deasserted for a supported instruction.
Prerequisites: A valid ADDI with a negative immediate has a public-port witness.; A valid ADDI using the zero source register has all outputs checked.; ADDI source-index routing and zero-destination write control have passing witnesses.
New factor: Deasserted valid input.
Stimulus: The previously witnessed legal ADDI with a zero source register, nonzero destination, and negative immediate, with valid deasserted.
Support/witness path: None required; the behavior is directly observable at the decoder outputs.
Public observations: All three index outputs reproduce their instruction fields.; Source-use, register-write, memory-read, memory-write, unsigned-load, and division controls are inactive.; Memory width and immediate are zero.
Forbidden: Do not require internal signals, a clock, or a reset.; Do not use unsupported or malformed instruction encodings.; Do not count the existing valid ADDI witness as new coverage.


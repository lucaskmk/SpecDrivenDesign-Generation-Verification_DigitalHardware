## Publica — incremento 1

Behavior: An invalid MEM/WB producer must not replace the register-file value.
Coverage gap: ID operand fallback when a matching MEM/WB producer is invalid
Prerequisites: The passing test witnesses forwarding from a valid, write-enabled MEM/WB producer to a matching nonzero ID source.
New factor: MEM/WB validity gating
Stimulus: Use the passing matching-producer scenario, changing only MEM/WB validity to inactive.
Support/witness path: None; the passing test supplies the eligible-producer witness.
Public observations: After combinational settling, require id_operand1 to equal id_rs1_data. Compare all four outputs with the public-port reference model.
Forbidden: Do not inspect internals, add state or clock assumptions, or count this case as evidence for other untested eligibility conditions.

## Publica — incremento 2

Behavior: ID operand 1 selects zero for an x0 source when neither producer is eligible.
Coverage gap: An x0 source must produce zero instead of its supplied operand data.
Prerequisites: The passing suite witnesses ID operand 1 fallback when MEM/WB is invalid.; The reference-model comparison also witnesses fallback on the other three outputs.
New factor: An x0 source index
Stimulus: A nonzero ID operand 1 data value with its source index set to x0 and both producers ineligible; use pairwise-distinct supplied data and producer values.
Support/witness path: None required: the selected operand is directly observable.
Public observations: ID operand 1 is zero rather than its supplied data.; All four outputs agree with the combinational reference model.
Forbidden: Requiring internal signals or state.; Treating this case as evidence for forwarding priority or producer eligibility.; Exhaustively enumerating source indices or data values.

## Publica — incremento 3

Behavior: A valid, matching MEM/WB producer with write enable deasserted does not forward to ID.
Coverage gap: MEM/WB write-enable suppression of ID forwarding
Prerequisites: Eligible MEM/WB forwarding to ID operand 1 has a passing witness.; ID operand 1 fallback when MEM/WB is invalid has a passing witness.; The existing suite also witnesses nonzero-source fallback on the other outputs and zero-source selection on ID operand 1.
New factor: MEM/WB write enable is deasserted
Stimulus: Use a valid MEM/WB producer matching a nonzero ID operand 1 source, with its write enable deasserted and EX/MEM ineligible. Use pairwise-distinct operand and producer values.
Support/witness path: None required; eligible MEM/WB forwarding and invalid-producer fallback already have passing witnesses.
Public observations: ID operand 1 selects its supplied register-file data. Compare all four outputs with the combinational reference model after settling.
Forbidden: Do not inspect internal signals or require state.; Do not count this case as evidence for EX forwarding, producer priority, or load exclusion.; Do not enumerate register indices or data values.

## Publica — incremento 4

Behavior: An eligible MEM/WB producer must not forward to an ID source with a different index.
Coverage gap: ID operand fallback when an eligible MEM/WB destination does not match its nonzero source index.
Prerequisites: The passing suite witnesses matching MEM/WB-to-ID forwarding and ID fallback when MEM/WB is invalid.
New factor: Eligible MEM/WB destination mismatch
Stimulus: An eligible MEM/WB producer with a nonzero destination different from ID operand 1's nonzero source index, an ineligible EX/MEM producer, and pairwise-distinct data inputs.
Support/witness path: None required; the passing matching-forwarding case supplies the prerequisite witness.
Public observations: ID operand 1 equals its supplied register-file data rather than the MEM/WB value. Compare all four outputs with the public decision-rule model.
Forbidden: Do not rely on internal signals, clocks, reset, exhaustive index enumeration, or additional eligibility changes.


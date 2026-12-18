## Publica — incremento 1

Behavior: An invalid EX/MEM producer must not forward, even when its bank and index match the EX operand.
Coverage gap: Suppression of an invalid EX/MEM producer with fallback to supplied EX data.
Prerequisites: The passing suite witnesses forwarding from a valid, matching integer EX/MEM producer to EX operand 1.
New factor: EX/MEM producer validity
Stimulus: An integer EX operand has a nonzero register index matching an invalid, non-load EX/MEM producer. Its supplied value differs from the producer value, and MEM/WB is ineligible.
Support/witness path: None required; the focal behavior is directly observable at the EX operand output.
Public observations: EX operand 1 equals its supplied EX data, not the invalid producer value.; Compare all six outputs with the combinational reference model.
Forbidden: Do not inspect internal signals or require pipeline state.; Do not treat other operand paths as newly covered merely because they are checked.

## Publica — incremento 2

Behavior: The EX operand selects its supplied data when the eligible EX/MEM destination index differs and MEM/WB is ineligible.
Coverage gap: An eligible EX/MEM producer with a different register index must not forward to an EX operand.
Prerequisites: A matching eligible integer EX/MEM producer forwards to EX operand 1.; EX operand 1 falls back to supplied data when the matching EX/MEM producer is invalid and MEM/WB is ineligible.; Unused operands return zero.
New factor: EX/MEM destination index mismatch
Stimulus: Use a nonzero integer EX source and an eligible integer EX/MEM producer with a different nonzero index. Make MEM/WB ineligible and give the supplied operand and producer distinct values. Mark the other operands unused.
Support/witness path: None.
Public observations: EX operand 1 equals its supplied data, not the EX/MEM value.; All unused operand outputs equal zero.
Forbidden: Accessing internal signals or requiring pipeline integration.; Adding a second focal behavior or treating different literal values as new coverage.; Using instruction encodings or assembly stimuli.

## Publica — incremento 3

Behavior: A matching EX/MEM load must not forward its value.
Coverage gap: EX/MEM load exclusion for a matching EX operand
Prerequisites: Matching eligible integer EX/MEM forwarding is witnessed.; EX fallback to supplied data with no eligible producer is witnessed.
New factor: EX/MEM load exclusion
Stimulus: Use a nonzero integer EX source matching a valid EX/MEM load destination, with distinct supplied and producer values and an ineligible MEM/WB producer. Mark the other operands unused.
Support/witness path: None; the focal behavior is directly observable.
Public observations: The matching EX operand equals its supplied data, not the EX/MEM value.; Compare all six outputs against the combinational reference model.
Forbidden: Do not infer or test a pipeline stall.; Do not require internal signals.; Do not add a matching eligible MEM/WB producer or test priority in this case.

## Publica — incremento 4

Behavior: An eligible EX/MEM producer must not forward to an EX operand when their indices match but their register banks differ.
Coverage gap: EX/MEM rejection of a same-index producer from a different register bank.
Prerequisites: The suite witnesses matching integer EX/MEM forwarding and fallback to supplied EX data.; It also witnesses invalid-producer rejection, index-mismatch rejection, EX/MEM load exclusion, and zero outputs for unused operands.
New factor: Cross-bank mismatch rejection
Stimulus: An integer EX operand and an eligible floating-point EX/MEM producer have the same nonzero index and distinct data values; MEM/WB is ineligible.
Support/witness path: None required; the matching integer-producer baseline is already witnessed by the passing suite.
Public observations: The EX operand output equals its supplied data rather than the EX/MEM producer value.
Forbidden: Requiring internal signals or pipeline state.; Treating this case as evidence of floating-point forwarding or pipeline integration.; Adding another producer selection or independent focal behavior.


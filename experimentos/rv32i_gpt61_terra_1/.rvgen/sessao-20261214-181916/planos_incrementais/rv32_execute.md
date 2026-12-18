## Publica — incremento 1

Behavior: A supported ADDI with a nonzero destination asserts rd_write.
Coverage gap: Destination write authorization for a nonzero destination.
Prerequisites: The passing suite witnesses the ADDI result through rd_data, but does not observe rd_write.
New factor: Nonzero-destination write authorization.
Stimulus: A legal ADDI with a nonzero destination and distinguishable input values.
Support/witness path: None; rd_write directly exposes the focal behavior.
Public observations: Check rd_write is asserted and compare every output against an independent reference model. Treat the other output checks as incidental, not newly covered behaviors.
Forbidden: Do not use internal signals, a clock, illegal instruction encodings, or claim coverage of x0 write suppression.

## Publica — incremento 2

Behavior: A destination-writing instruction targeting x0 deasserts rd_write but still produces its computed value on rd_data.
Coverage gap: Destination write suppression for an ADDI targeting x0 while retaining its computed result.
Prerequisites: The smoke test witnesses a positive-immediate ADDI result through rd_data.; The approved case witnesses negative-immediate ADDI execution, nonzero-destination write authorization, and all specified outputs for that input.; The approved case also witnesses the default outputs and rs2_data routing for one non-store instruction.
New factor: Write suppression for destination x0.
Stimulus: Use the approved negative-immediate ADDI scenario with the destination changed from a nonzero register to x0; retain the same supplied input values.
Support/witness path: None; the focal behavior is directly observable at the public outputs.
Public observations: rd_write is deasserted while rd_data retains the computed ADDI result.; next_pc, data_addr, data_write, data_width, and data_write_data match the independent reference for the same inputs.
Forbidden: Do not inspect internal signals or assume register-file behavior.; Do not change another semantic factor or use an illegal instruction.; Do not count the previously witnessed ADDI calculation as new coverage.

## Publica — incremento 3

Behavior: For ADDI, next_pc follows the supplied PC plus four.
Coverage gap: Dependence of sequential next_pc on a changing PC.
Prerequisites: A passing legal ADDI witness.; A passing sequential next_pc witness at a zero PC.
New factor: PC dependence of sequential next_pc
Stimulus: A legal ADDI with a nonzero destination and reset inactive, with distinct binary inputs held fixed except for two different PC values that do not cause wraparound.
Support/witness path: None needed; next_pc is directly observable.
Public observations: Compare every output against an independent reference for each PC value.; Verify that next_pc tracks each PC plus four and that the other outputs remain unchanged.
Forbidden: Do not access implementation internals or assume retained state.; Do not use illegal or reserved instruction encodings.; Do not introduce PC wraparound or another control-flow class into this case.

## Publica — incremento 4

Behavior: Reset suppresses ADDI writeback and drives the specified reset outputs; normal ADDI behavior returns when reset is deasserted.
Coverage gap: Combinational active-high reset override during a destination-writing arithmetic instruction.
Prerequisites: The passing suite witnesses ADDI results and nonzero-destination write authorization.; It witnesses suppression of write authorization for an ADDI destination of x0 while retaining the computed result.; It witnesses sequential next-PC dependence on pc and the other ADDI outputs for representative inputs.
New factor: Active-high reset override of ADDI.
Stimulus: A legal ADDI with a nonzero destination, nonzero computed result, distinct supplied operands, and a nonzero PC, under both reset levels.
Support/witness path: Use the inactive-reset ADDI result as the support baseline and check restoration after reset release. This support does not count as new coverage.
Public observations: After combinational settling, compare every output against an independent reference for each reset level.; During reset, verify disabled register and memory writes, zero destination data and data address, sequential next PC, default width, and unchanged routing of rs2_data to data_write_data.
Forbidden: Do not access internal signals or assume a clock or retained state.; Do not use illegal or malformed instruction encodings.; Do not claim reset suppression of a store or coverage of other instruction classes from this case.


## Publica — incremento 1

Behavior: With reset deasserted and hold and bubble low, instr_out captures instr_in.
Coverage gap: Normal capture routing from instr_in to instr_out
Prerequisites: Normal capture with hold and bubble low is witnessed by the existing pc_in-to-pc_out case.
New factor: Instruction-field routing
Stimulus: Use a normal-capture scenario with a distinctive instruction input value.
Support/witness path: None required.
Public observations: After capture, instr_out equals instr_in.
Forbidden: Do not require internal signals.; Do not claim coverage of other input-to-output routes, valid_in behavior, hold, bubble, or reset.

## Publica — incremento 2

Behavior: On normal capture, rs1_data_out receives rs1_data_in unchanged.
Coverage gap: Normal capture routes rs1_data_in to rs1_data_out
Prerequisites: Normal capture is already witnessed for pc_out and instr_out. No prior stored state is needed for this route witness.
New factor: rs1_data input-to-output routing
Stimulus: Use normal capture with a distinctive rs1_data_in value and valid_in asserted.
Support/witness path: None.
Public observations: After the capture edge settles, rs1_data_out equals rs1_data_in.
Forbidden: Do not require internal signals or hierarchy.; Do not count assertions about other outputs as new coverage.; Do not use an illegal or reserved instruction encoding.

## Publica — incremento 3

Behavior: With hold and bubble inactive, normal capture copies rs2_data_in to rs2_data_out.
Coverage gap: Normal capture does not yet have a public-port witness for the rs2_data_in to rs2_data_out route.
Prerequisites: Normal capture with hold and bubble inactive is witnessed by the existing pc_out, instr_out, and rs1_data_out cases.
New factor: rs2_data input-to-output routing
Stimulus: A normal capture with valid asserted, distinct values on the data inputs, and a legal instruction assembled from accepted RV32IMB_ZICOND source.
Support/witness path: None; the focal route is directly observable in the normal-capture transaction.
Public observations: rs2_data_out equals rs2_data_in after capture.
Forbidden: Do not require internal signals or hierarchy.; Do not count any support behavior as newly covered.; Do not use reserved, illegal, unallocated, or malformed instruction encodings.

## Publica — incremento 4

Behavior: Normal capture copies the input data fields regardless of valid_in and captures valid_in into valid_out.
Coverage gap: Normal capture when valid_in is low: the data fields must still be copied and valid_out must be low.
Prerequisites: Passing witnesses establish normal input-to-output routing for pc, instruction, rs1 data, and rs2 data.; Use a legal instruction source accepted by assemble_rv32imb_zicond.
New factor: Normal capture with valid_in low.
Stimulus: Present distinct nonzero values on all data inputs, select normal capture, and set validity low.
Support/witness path: None; existing passing cases provide routing witnesses, and this case needs no prior state.
Public observations: pc_out, instr_out, rs1_data_out, and rs2_data_out match their respective inputs.; valid_out is low.
Forbidden: Do not require internal signals or hierarchy.; Do not use reserved, illegal, unallocated, or malformed instruction encodings.; Do not claim hold, bubble, reset-priority, or simultaneous-control-priority coverage from this case.


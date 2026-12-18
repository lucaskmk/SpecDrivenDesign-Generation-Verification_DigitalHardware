## Publica — incremento 1

Behavior: With all control inputs low, select normal advance: pc_next is pc_sequential and all hold, flush, and bubble outputs are deasserted.
Coverage gap: Normal advance action
Prerequisites: none
New factor: Normal advance action
Stimulus: Scenario class: all three control inputs are low, with sequential and redirect addresses chosen to distinguish their routing.
Support/witness path: None required.
Public observations: Assert pc_next equals pc_sequential.; Assert pc_hold, if_id_hold, if_id_flush, id_ex_hold, id_ex_bubble, and ex_mem_bubble are all deasserted.
Forbidden: Do not claim evidence for dependency detection or divider qualification.; Do not require internal signals or hierarchy.; Do not treat the existing redirect pc_next assertion as evidence for unasserted control outputs.

## Publica — incremento 2

Behavior: When load-use is the selected action, assert the complete load-use row: hold the PC and IF/ID, use pc_sequential for pc_next, bubble ID/EX, and do not flush IF/ID or bubble EX/MEM.
Coverage gap: Load-use stall action row: no passing public-port witness asserts the load-use stall outputs.
Prerequisites: Normal advance has a passing witness as the baseline.; The component is combinational, so no prior state or support sequence is required.
New factor: Load-use stall selection.
Stimulus: Assert only the load-use control, with the other control inputs inactive and the sequential and redirect addresses distinct.
Support/witness path: None; the selected action and its outputs are directly observable through the declared ports.
Public observations: pc_hold is asserted and pc_next equals pc_sequential.; if_id_hold is asserted; if_id_flush is deasserted.; id_ex_hold is deasserted; id_ex_bubble is asserted.; ex_mem_bubble is deasserted.
Forbidden: Do not require internal signals or dependency-detection metadata.; Do not claim this component detects load-use dependencies; it only responds to load_use_hazard.

## Publica — incremento 3

Behavior: With only div_pending asserted, select the divider-stall action.
Coverage gap: Divider-stall action row has no passing public-port witness.
Prerequisites: None; the public inputs and outputs are sufficient.
New factor: Divider-stall action selection.
Stimulus: Drive div_pending asserted while load_use_hazard and redirect are deasserted, with distinct sequential and redirect addresses.
Support/witness path: None; no support sequence is needed.
Public observations: Assert the complete divider-stall row: pc_hold and if_id_hold and id_ex_hold and ex_mem_bubble asserted; if_id_flush and id_ex_bubble deasserted; pc_next equals pc_sequential.
Forbidden: Do not inspect internals, infer dependency detection, or treat this isolated action as evidence of priority over redirect or load-use.

## Publica — incremento 4

Behavior: A selected redirect asserts IF/ID flush and ID/EX bubble while leaving the other hold and bubble controls deasserted.
Coverage gap: Redirect action row: the current redirect witness checks pc_next only, not the associated control outputs.
Prerequisites: Normal advance, load-use stall, divider stall, and redirect target selection already have passing public-port witnesses.
New factor: Redirect action control outputs
Stimulus: A redirect selected without a higher-priority divider stall or load-use stall, with distinct sequential and target addresses.
Support/witness path: None required.
Public observations: pc_next selects the redirect target.; if_id_flush and id_ex_bubble are asserted.; pc_hold, if_id_hold, id_ex_hold, and ex_mem_bubble are deasserted.
Forbidden: Do not require internal signals or hierarchy.; Do not claim evidence for priority interactions or address-boundary behavior.


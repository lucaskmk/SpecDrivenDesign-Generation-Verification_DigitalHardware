## Publica — incremento 1

Behavior: With no exceptional class active, all pipeline control outputs are inactive.
Coverage gap: Normal advance has no public-port witness.
Prerequisites: The passing suite witnesses only pc_hold during an unfinished valid division; it does not check the other six outputs.
New factor: Normal advance
Stimulus: A valid non-divider EX instruction with no redirect or load, and no valid ID instruction.
Support/witness path: None; normal advance is directly observable.
Public observations: After combinational settling, check that all seven control outputs are zero.
Forbidden: Do not require internal signals, state registers, reset, or MEM/WB behavior.; Do not count support behavior as newly covered.

## Publica — incremento 2

Behavior: A valid unfinished division selects the divider-wait control vector.
Coverage gap: The complete divider-wait control vector has not been observed.
Prerequisites: The suite witnesses normal advance across all outputs and divider-wait assertion of pc_hold.
New factor: The complete divider-wait control vector
Stimulus: A valid EX division whose result is not done, without competing redirect or load-use indications.
Support/witness path: None required; the control vector is directly observable.
Public observations: After combinational settling, compare all seven outputs with the divider-wait row of the contract: pc_hold, if_id_hold, id_ex_hold and ex_mem_flush asserted; the other outputs deasserted.
Forbidden: Do not use internal signals, a clock, reset, or assumptions about MEM/WB or pipeline state registers.

## Publica — incremento 3

Behavior: A valid EX redirect selects the redirect control vector when no divider wait or load-use hazard applies.
Coverage gap: Standalone EX redirect control class
Prerequisites: Normal advance has a passing witness for all seven outputs.; Divider wait has a passing witness for all seven outputs.; The current suite has no witness for redirect or load-use controls.
New factor: EX redirect
Stimulus: A valid EX instruction requests a redirect, with divider wait and load-use hazard absent.
Support/witness path: None; the focal behavior is directly observable.
Public observations: {'pc_hold': 0, 'pc_redirect': 1, 'if_id_hold': 0, 'if_id_flush': 1, 'id_ex_hold': 0, 'id_ex_flush': 1, 'ex_mem_flush': 0}
Forbidden: Do not combine the redirect with divider wait or a load-use hazard.; Do not require internal signals, a clock, reset, or MEM/WB observations.

## Publica — incremento 4

Behavior: A valid division with div_done asserted selects normal advance.
Coverage gap: Divider completion removes divider wait when no other exceptional class applies.
Prerequisites: Normal advance has a passing witness for all seven outputs.; Divider wait has a passing witness for all seven outputs.; A valid EX redirect has a passing witness for all seven outputs.
New factor: Divider completion
Stimulus: Use the existing divider-wait scenario with div_done asserted instead of deasserted.
Support/witness path: None required.
Public observations: All seven control outputs are inactive after combinational settling.
Forbidden: Do not require internal signals, a clock, or reset.; Do not introduce a simultaneous redirect or load-use hazard.


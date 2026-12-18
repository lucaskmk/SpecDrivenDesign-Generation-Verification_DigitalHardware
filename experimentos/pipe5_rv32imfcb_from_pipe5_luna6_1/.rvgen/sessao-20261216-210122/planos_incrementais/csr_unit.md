## Publica — incremento 1

Behavior: A previously nonzero frm is asynchronously cleared and remains at its reset value after reset release.
Coverage gap: Reset state remains observable after asynchronous reset is released without a state update
Prerequisites: The existing suite witnesses the reset value of fs_enabled.; The public frm output exposes the state needed to observe this behavior.
New factor: Persistence of asynchronously reset frm after reset release
Stimulus: A legal committed CSR write establishes a nonzero frm as support, followed by an asynchronous reset pulse completed between state updates.
Support/witness path: Use a legal CSRRWI write to frm with a nonzero immediate and commit it; treat that write only as setup, not as newly covered behavior.
Public observations: frm is zero after the asynchronous reset pulse is released.
Forbidden: Do not count the supporting CSR write as newly covered behavior.; Do not require internal state or assert unrelated reset defaults.

## Publica — incremento 2

Behavior: An external exception is reported only when the instruction-valid input is asserted.
Coverage gap: Validity gating of external-exception reporting when valid is deasserted.
Prerequisites: The passing suite already witnesses asynchronous reset; no CSR state setup is required.
New factor: Instruction-valid qualification of an external exception.
Stimulus: Present an assembler-accepted no-op instruction with instruction validity deasserted while the external-exception request is asserted.
Support/witness path: 
Public observations: Observe that trap_valid is deasserted.
Forbidden: Do not inspect implementation internals.; Do not assert trap_cause or trap_tval when trap_valid is deasserted.; Do not use reserved, illegal, unallocated, or malformed instruction encodings.; Do not count the support no-op as newly covered behavior.

## Publica — incremento 3

Behavior: A valid legal CSR write request leaves the selected CSR unchanged when csr_commit is deasserted.
Coverage gap: Commit qualification: an effective CSR write with csr_commit deasserted does not change the CSR state.
Prerequisites: Asynchronous reset establishes a known frm value, witnessed by the passing reset cases.; A committed CSR write is already witnessed by the passing frm update case.
New factor: CSR commit deasserted
Stimulus: Present a legal CSRRWI instruction targeting frm with a nonzero immediate while the instruction is valid and csr_commit is deasserted.
Support/witness path: Use the reset-established frm value as the initial state; no additional support transaction is needed.
Public observations: After the CSR update edge, frm remains at its reset value.
Forbidden: Do not access implementation internals.; Do not add another committed-write case or vary unrelated instruction behavior.; Do not use reserved, illegal, unallocated, or malformed instruction encodings.

## Publica — incremento 4

Behavior: Reset immediately suppresses trap, illegal, CSR-result-write, and MRET indications.
Coverage gap: Asynchronous reset deasserts action outputs even when a valid trap instruction is presented.
Prerequisites: none
New factor: Asynchronous reset suppression of action outputs
Stimulus: Present a valid legal EBREAK instruction while asynchronous reset is asserted.
Support/witness path: 
Public observations: trap_valid is deasserted; csr_illegal is deasserted; csr_result_write is deasserted; mret is deasserted
Forbidden: Do not require internal signals or hierarchy access.; Do not assert unrelated reset-state values as evidence for this focal behavior.


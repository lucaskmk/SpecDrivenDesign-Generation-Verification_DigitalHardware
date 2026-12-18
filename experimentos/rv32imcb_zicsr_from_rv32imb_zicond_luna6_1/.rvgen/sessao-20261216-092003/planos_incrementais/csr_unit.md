## Publica — incremento 1

Behavior: Inactive CSR requests produce the specified inactive outputs.
Coverage gap: Inactive CSR request outputs: csr_read_data is zero and csr_illegal is zero when csr_req is inactive.
Prerequisites: The existing valid misa read provides a witness with csr_req active; no prior state changes are needed.
New factor: csr_req is inactive.
Stimulus: An inactive CSR request while the other inputs select a supported CSR and valid operation.
Support/witness path: None; the inactive outputs are directly observable through the public ports.
Public observations: csr_read_data is zero.; csr_illegal is zero.
Forbidden: Do not require implementation internals.; Do not add a write, trap, MRET, or counter behavior to the case.

## Publica — incremento 2

Behavior: CSRRW always requests a write, including with a zero source.
Coverage gap: An effective CSRRW to a read-only CSR is illegal even when its source is zero.
Prerequisites: The suite has a public witness for an active supported-CSR request and a public witness for inactive-request outputs.; No state initialization beyond reset is needed for the legality observation.
New factor: Zero-source CSRRW remains an effective write.
Stimulus: Request a CSRRW with a zero source to a read-only counter alias.
Support/witness path: None.
Public observations: csr_illegal is asserted.
Forbidden: Do not infer legality from internal signals or hierarchy.; Do not count the read-only CSR's returned value or any counter behavior as newly covered.; Do not use an unsupported CSR address, invalid operation encoding, or malformed instruction.

## Publica — incremento 3

Behavior: A zero-source CSRRS to a read-only CSR suppresses the write and is legal.
Coverage gap: Omitted zero-source CSRRS writes permit a legal read of a read-only CSR.
Prerequisites: The existing passing case witnesses that a zero-source CSRRW to the read-only cycle counter is illegal.
New factor: CSRRS with a zero source omits the write.
Stimulus: Request a CSRRS read of the read-only cycle counter alias with a zero register source.
Support/witness path: Use the already passing zero-source CSRRW case on the same read-only counter as the contrasting witness; no additional support sequence is needed.
Public observations: csr_illegal is low for the active request.
Forbidden: Do not use an unsupported CSR address or invalid operation encoding.; Do not assert behavior through internal signals or hierarchy.; Do not count counter read routing or counter timing as newly covered.

## Publica — incremento 4

Behavior: An active request to a nonexistent CSR reports illegal and returns zero read data.
Coverage gap: A valid CSR operation addressing a nonexistent CSR has no public-port witness.
Prerequisites: An active CSR request is already exercised.; A valid CSR operation is already exercised.
New factor: The requested CSR address is nonexistent.
Stimulus: Issue one legal CSR operation to an unimplemented CSR address.
Support/witness path: No support sequence is needed. Active requests and valid CSR operations are witnessed by test_zero_source_csrrw_to_read_only_counter_is_illegal and test_zero_source_csrrs_cycle_alias_is_legal.
Public observations: csr_illegal is asserted.; csr_read_data is zero.
Forbidden: Do not use a reserved, illegal, unallocated, or malformed instruction encoding.; Do not inspect implementation internals.; Do not add unrelated operation, reset, or state-update coverage.


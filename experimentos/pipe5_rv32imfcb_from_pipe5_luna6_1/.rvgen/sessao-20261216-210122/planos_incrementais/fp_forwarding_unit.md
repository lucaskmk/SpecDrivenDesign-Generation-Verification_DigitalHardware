## Publica — incremento 1

Behavior: Each output passes through its corresponding input data when neither stage forwards to that source.
Coverage gap: Input-data pass-through: no current assertion checks an output when neither forwarding stage supplies a matching eligible write.
Prerequisites: None. The existing suite does witness eligible EX/MEM forwarding to fs3, but that behavior is not needed to establish pass-through.
New factor: Unforwarded input pass-through.
Stimulus: Use distinct source addresses and input data, with both write enables deasserted and neither destination matching a source. Vary one source input word while holding the other inputs fixed; check that only its corresponding output changes and matches its input.
Support/witness path: 
Public observations: Check fs1_data_out, fs2_data_out, and fs3_data_out against their corresponding input data.; Check that changing one source input affects only its corresponding output.
Forbidden: Do not require internal signals or hierarchy.; Do not claim forwarding priority, load exclusion, write-enable gating, boundary-address behavior, duplicate-source routing, or data-independence coverage from this case.

## Publica — incremento 2

Behavior: A matching source selects MEM/WB data when MEM/WB writes are enabled and EX/MEM forwarding is ineligible.
Coverage gap: MEM/WB forwarding
Prerequisites: Combinational pass-through has public-port evidence.; EX/MEM forwarding has public-port evidence.
New factor: MEM/WB forwarding
Stimulus: Use one source address that matches the MEM/WB destination and does not match an eligible EX/MEM destination. Enable the MEM/WB write and leave the other source addresses unmatched. Use distinguishable input and stage data.
Support/witness path: None required.
Public observations: The matching source output equals MEM/WB data.; The other two outputs equal their respective input data.
Forbidden: Do not inspect internal signals.; Do not add a clock or reset.; Do not combine this case with priority, load exclusion, duplicate addresses, or boundary-address behavior.

## Publica — incremento 3

Behavior: A destination match alone is insufficient to cause forwarding.
Coverage gap: A matching EX/MEM destination does not forward when the EX/MEM write enable is deasserted.
Prerequisites: Pass-through is witnessed for all three source ports.; Eligible EX/MEM forwarding is witnessed for fs3.
New factor: EX/MEM write-enable gating
Stimulus: Arrange one source port to match the EX/MEM destination while EX/MEM writing is disabled, EX/MEM load exclusion is inactive, and MEM/WB writing is disabled. Keep the other source ports nonmatching and use distinct input and stage data.
Support/witness path: Use the established pass-through case as the fallback witness and the established eligible EX/MEM case as the forwarding-path witness. Treat both only as support; the new case focuses on a destination match with the corresponding write enable deasserted.
Public observations: The matching source output equals its own input data.; Each nonmatching source output equals its own input data.
Forbidden: Do not require internal signals or hierarchy.; Do not claim coverage of EX/MEM load exclusion, priority, or other source-port forwarding.; Do not use non-binary addresses or malformed instruction encodings.

## Publica — incremento 4

Behavior: An EX/MEM load is not forwarded.
Coverage gap: EX/MEM load exclusion when EX/MEM write is asserted and its destination matches a source.
Prerequisites: Pass-through is witnessed for all three outputs.; Eligible EX/MEM forwarding is witnessed for fs3.; EX/MEM write-enable gating is witnessed for fs3.
New factor: EX/MEM load exclusion
Stimulus: Use one source whose address matches ex_mem_fd, assert ex_mem_fp_write and ex_mem_fp_load, and disable MEM/WB forwarding. Keep the other source addresses nonmatching.
Support/witness path: No support sequence is needed: the load-exclusion behavior is directly observable. Existing pass-through and eligible EX/MEM forwarding witnesses establish the comparison cases; they are support evidence, not newly covered behavior.
Public observations: The matching source output equals its own input data rather than ex_mem_fp_result. The nonmatching outputs retain their respective input data.
Forbidden: Do not require hierarchy or internal signals.; Do not add MEM/WB fallback, priority, or f0 behavior to this case.; Do not treat support witnesses as newly covered behavior.


## Publica — incremento 1

Behavior: An EX/MEM destination match does not forward when ex_mem_reg_write is low.
Coverage gap: EX/MEM write-enable exclusion for a matching rs1 source, with fallback to the input value when MEM/WB is disabled.
Prerequisites: The passing suite witnesses EX/MEM forwarding for a matching rs1 source when EX/MEM is enabled.; The public interface exposes rs1_data_out for observing the selected value.
New factor: EX/MEM write-enable suppression.
Stimulus: Use the existing matching rs1 source and EX/MEM destination scenario, disable EX/MEM writes, and keep MEM/WB disabled.
Support/witness path: The existing passing EX/MEM rs1 forwarding case is the support witness for the otherwise-matching setup. Do not count that support behavior as new coverage.
Public observations: rs1_data_out equals rs1_data_in.
Forbidden: Do not require internal signals or hierarchy.; Do not assert additional behavior for rs2.; Do not add a second semantic factor such as a load exclusion or address mismatch.

## Publica — incremento 2

Behavior: A matching, enabled, nonzero MEM/WB destination supplies mem_wb_data to rs1_data_out when EX/MEM is ineligible.
Coverage gap: MEM/WB selection for rs1 has no public-port witness.
Prerequisites: The existing rs1 EX/MEM and input-fallback witnesses establish observable rs1 routing. No additional support behavior is needed.
New factor: MEM/WB forwarding selection
Stimulus: Use a nonzero rs1 address matching an enabled, nonzero MEM/WB destination; make EX/MEM ineligible and use distinct input and writeback data values.
Support/witness path: 
Public observations: rs1_data_out equals mem_wb_data after combinational settling.
Forbidden: Do not require or inspect internal signals or hierarchy.; Do not introduce a clock, reset, or stateful sequence.; Do not count the existing EX/MEM forwarding or fallback behavior as new coverage.

## Publica — incremento 3

Behavior: When eligible EX/MEM matches rs2_addr, rs2_data_out selects ex_mem_result.
Coverage gap: EX/MEM forwarding to rs2 is not yet observed at the public output.
Prerequisites: EX/MEM forwarding to rs1 has a passing public-port witness.; rs2 fallback to rs2_data_in has a passing public-port witness.
New factor: EX/MEM forwarding to rs2
Stimulus: Use distinct nonzero source addresses, with an enabled non-load EX/MEM destination matching only rs2_addr; disable MEM/WB forwarding.
Support/witness path: None; the focal behavior is directly observable through the public ports.
Public observations: rs2_data_out equals ex_mem_result.; rs1_data_out remains equal to rs1_data_in.
Forbidden: Do not require internal signals or hierarchy.; Do not add a clock or reset.; Do not treat rs1 forwarding as newly covered.

## Publica — incremento 4

Behavior: A matching MEM/WB destination does not forward when its write enable is low.
Coverage gap: MEM/WB write-enable exclusion for a matching source
Prerequisites: MEM/WB forwarding to rs1 has a passing public-port witness.; Input-value fallback for rs1 has a passing public-port witness.
New factor: MEM/WB write-enable exclusion
Stimulus: Use a nonzero rs1 address matching a nonzero MEM/WB destination, disable EX/MEM forwarding, and set the MEM/WB write enable low.
Support/witness path: None required.
Public observations: rs1_data_out equals rs1_data_in.; rs2_data_out remains equal to its corresponding input value.
Forbidden: Do not require internal signals or hierarchy.; Do not add another EX/MEM write-enable suppression case.


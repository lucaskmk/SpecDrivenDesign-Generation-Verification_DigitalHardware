## Publica — incremento 1

Behavior: With the EX/MEM destination still equal to the integer source of channel a, no forwarding is selected when EX/MEM writes neither register space.
Coverage gap: Write-enable qualification of forwarding: an EX/MEM destination index that equals the EX source must not forward when that stage writes no register (T1 step 2). The current suite only shows the enabled match, so a design that forwards on index equality alone would still pass.
Prerequisites: The existing test_mem_integer_forward_to_fwd_a witnesses the positive EX/MEM integer match on fwd_a, using a nonzero source index. No other prerequisite is needed.
New factor: EX/MEM integer write-enable deassertion
Stimulus: Use the same scenario as the existing EX/MEM integer match on channel a, changing only the EX/MEM integer write enable to inactive. Keep the matching nonzero index, the integer space selection and all other baseline values.
Support/witness path: No support sequence is needed. The component is combinational and fwd_a is directly observable. The existing enabled-match test is the positive control.
Public observations: fwd_a selects the ID/EX value (no forwarding). Because the strategy requires all four outputs to be checked on each vector, also confirm that fwd_b and fwd_c select no forwarding and load_use_stall is inactive. These extra checks are not counted as newly covered behaviors.
Forbidden: Do not change any index, stage, register space or channel. Do not enable any other write enable, ID use flag or load indication. Do not add MEM/WB matching, priority or load-use scenarios. Do not access internals or assume a clock or reset.

## Publica — incremento 2

Behavior: A matching integer write held only in MEM/WB selects the MEM/WB result on fwd_a.
Coverage gap: MEM/WB forwarding is unwitnessed: no passing test produces the MEM/WB selector on any forwarding output (T1, WB stage). Also still without a witness are load-use assertion, FP-space matching, the other channels, EX/MEM-over-MEM/WB priority and the integer index-zero exclusion.
Prerequisites: Integer EX/MEM forwarding to fwd_a on a matching, enabled destination is witnessed. Suppression of forwarding for a matching index without a write enable is also witnessed.
New factor: Producer stage is MEM/WB
Stimulus: Start from the normative baseline. Make the MEM/WB destination equal to the first EX source, which is a nonzero integer register, and enable only the MEM/WB integer write. EX/MEM neither matches nor writes, the EX instruction is not a load, and no ID source is marked as used.
Support/witness path: No support sequence is needed. The component is combinational and the focal behavior is directly observable on fwd_a after settling.
Public observations: fwd_a selects the MEM/WB result. fwd_b and fwd_c select no forwarding, and load_use_stall is inactive.
Forbidden: Do not add EX/MEM and MEM/WB competing matches, FP-space selection, other forwarding channels, integer index zero, load-use conditions, index sweeps or exhaustive enumeration. Do not access internal signals or assume a clock or reset.

## Publica — incremento 3

Behavior: load_use_stall is asserted when an integer load in EX writes a nonzero register that the ID instruction reads through its first integer source.
Coverage gap: Load-use detection has no positive witness. Every existing test expects load_use_stall to be inactive or does not check it. The least complex instance is an integer load in EX whose nonzero destination matches the first integer source used in ID (T5, consumer rs1).
Prerequisites: Applying a full input vector with combinational settling and observing all four outputs through public ports is already witnessed by the passing suite. The load-use output does not depend on any forwarding behavior, so no other support is needed.
New factor: integer load-use detection
Stimulus: Start from the normative baseline vector. Make the EX instruction a load that writes an integer destination equal to the first ID source index, which is nonzero, and mark that ID source as an integer read. Leave all other ID use flags, FP write enables and EX/MEM and MEM/WB write enables inactive.
Support/witness path: No support sequence is needed. The component is purely combinational, and load_use_stall directly witnesses the behavior in a single vector.
Public observations: load_use_stall is active. fwd_a, fwd_b and fwd_c all select the ID/EX value.
Forbidden: Do not add FP consumers or FP destinations, the second or third ID source, destination register zero, negative variants that clear the load flag, use flag or write enable, index bit sweeps, or active forwarding matches. Do not access internals or use a clock or reset.

## Publica — incremento 4

Behavior: An integer EX source of register zero is excluded from forwarding despite an otherwise valid EX/MEM integer write match.
Coverage gap: Edge case x0: an integer source with index zero must never be forwarded, even when a producer has a matching destination and its integer write enable set. No current test drives a zero source or destination index.
Prerequisites: EX/MEM integer match forwarding on fwd_a, witnessed by test_mem_integer_forward_to_fwd_a; No forwarding on a matching index without a write enable, witnessed by test_mem_index_match_without_write_enable_does_not_forward
New factor: Register index zero in the integer space
Stimulus: Start from the passing scenario where an EX/MEM integer write matches the integer source of channel a. Keep every control input unchanged, and make both that EX source and the EX/MEM destination refer to register zero.
Support/witness path: No support sequence is needed because the component is combinational and the existing nonzero-index EX/MEM forwarding test is the positive control. A single settled vector observes the exclusion directly on the public outputs.
Public observations: fwd_a selects the ID/EX value (no forwarding); fwd_b and fwd_c select no forwarding; load_use_stall stays deasserted
Forbidden: Changing the register space to FP or asserting f0 behavior; Adding a MEM/WB match or testing priority; Testing channel b or channel c as a focal behavior; Testing load-use with destination zero; Enumerating indices or write-enable combinations; Accessing internal signals; Using clock or reset


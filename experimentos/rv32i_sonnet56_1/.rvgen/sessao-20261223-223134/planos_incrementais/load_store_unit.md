## Publica — incremento 1

Behavior: During a memory access, data_width reports the byte width code taken from the low bits of funct3.
Coverage gap: Width generation (strategy 4) has no witness. The passing smoke test drives a memory access but asserts only load_data, so data_width has never been checked. This also blocks the later is_mem override case, which needs a witnessed funct3-following width first.
Prerequisites: The existing smoke test witnesses a signed byte load with is_mem asserted, at the lowest byte lane, using the first source word.
New factor: Observation of bus width generation on data_width
Stimulus: Reuse the already witnessed scenario unchanged: a signed byte load flagged as a memory access, at the lowest byte lane of the first source word. Drive every input and let the combinational outputs settle without a clock.
Support/witness path: No support sequence is needed. The component is combinational, and data_width is directly observable on its public port.
Public observations: data_width equals the byte access code defined in the Operations table, compared over all of its bits.
Forbidden: Do not use a clock or reset.; Do not access internal signals.; Do not vary funct3, is_mem, addr_low or data_read_data from the witnessed scenario.; Do not count load_data formatting as newly covered.

## Publica — incremento 2

Behavior: When the current instruction is not a memory access, data_width reports the word code instead of the code carried by funct3.
Coverage gap: Width generation for a non-memory instruction (is_mem deasserted) has no witness. Every existing case asserts is_mem, so nothing shows that is_mem chooses between the funct3-derived code and the constant word code.
Prerequisites: data_width follows funct3 for a byte access with is_mem asserted (witnessed by data_width_follows_funct3_for_byte_access)
New factor: is_mem deasserted
Stimulus: Reuse the already witnessed byte-load selector, byte lane and source word, changing only the memory-access flag to deasserted. Drive every input and let the combinational outputs settle.
Support/witness path: No support sequence is needed. The component is combinational and data_width is directly observable on its public port.
Public observations: data_width equals the word code over both of its bits
Forbidden: Sweeping other funct3 values; Sweeping addr_low or swapping the source word; Asserting load_data independence from is_mem; Using a clock, a reset or internal signals

## Publica — incremento 3

Behavior: An unsigned byte load fills all bits above the selected byte with zero, even when the selected byte has its most significant bit set.
Coverage gap: Zero extension of a loaded byte (LBU) has no witness. The accumulated suite checks load_data only for signed LB at the lowest byte lane. Later gaps include byte lane selection, halfword and word loads, and the unused funct3 values.
Prerequisites: Selection and sign extension of the lowest byte lane, witnessed by the LB smoke test on the first source word.; A byte-wide memory access flagged with is_mem asserted, witnessed by the byte data_width case.
New factor: Zero extension of the selected byte.
Stimulus: Repeat the input setting of the signed byte load witness: memory access asserted, lowest byte lane, and the first source word, whose selected byte is negative. Change only the load kind to unsigned byte.
Support/witness path: No support transaction is needed. The component is combinational and load_data exposes the focal behavior directly.
Public observations: load_data, compared over all bits, equals the selected byte with every higher bit zero.
Forbidden: Changing the byte lane, source word or is_mem relative to the signed byte witness.; Adding halfword, word or unused funct3 loads.; Asserting data_width as newly covered behavior.; Using clock, reset or internal signals.; Sweeping multiple operands or addresses.

## Publica — incremento 4

Behavior: A word load returns the whole 32-bit memory word on load_data, unmodified.
Coverage gap: LW load class (funct3 word code): no passing test shows that load_data returns the full source word. The existing load_data witnesses cover only LB and LBU at byte lane zero.
Prerequisites: Passing witness that load_data is formatted from data_read_data according to funct3 (LB at byte lane zero); Passing witness that changing funct3 changes the load formatting (LBU at byte lane zero)
New factor: Word-size load selection through funct3
Stimulus: A memory access using the LW load kind at the lowest byte lane, with a source word of four distinct bytes, so that byte or halfword truncation and extension are all distinguishable from the full word.
Support/witness path: No support sequence is needed. The component is combinational, so drive all inputs and read load_data directly after the outputs settle.
Public observations: load_data equals data_read_data over all 32 bits
Forbidden: Internal signal or hierarchy access; Clock or reset usage; Sweeping addr_low or testing misaligned word behavior; Toggling is_mem; Asserting data_width as newly covered behavior; Halfword loads or other byte lanes; Unused funct3 encodings; Enumerating multiple source words


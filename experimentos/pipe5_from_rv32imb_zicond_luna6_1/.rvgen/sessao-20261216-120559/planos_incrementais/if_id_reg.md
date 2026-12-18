## Publica — incremento 1

Behavior: Deasserting reset does not itself change outputs.
Coverage gap: Reset deassertion leaves the cleared outputs unchanged until a rising edge applies the timing rules.
Prerequisites: Asynchronous reset establishes the canonical cleared outputs; this already has a passing public-port witness.
New factor: Reset deassertion has no immediate effect.
Stimulus: A reset-cleared entry with reset deasserted and enable and flush inactive.
Support/witness path: Use the already-witnessed asynchronous reset to establish the cleared entry, then deassert reset while enable and flush remain inactive.
Public observations: After reset deassertion, pc_out and instr_out retain their canonical cleared values.; valid_out remains low.
Forbidden: Do not require internal signals or hierarchy.; Do not count reset assertion as new coverage.

## Publica — incremento 2

Behavior: With reset and flush inactive, an enabled capture routes the supplied PC unchanged to pc_out and sets valid_out.
Coverage gap: Enabled capture and PC routing
Prerequisites: Asynchronous reset establishes the cleared entry.; Reset deassertion alone preserves the cleared outputs.
New factor: Enabled PC capture
Stimulus: Normal operation with enable asserted and a distinguishable PC input.
Support/witness path: Use the already-witnessed asynchronous reset behavior to establish a known cleared entry, then deassert reset. Treat this only as setup; the enabled capture is the focal behavior.
Public observations: pc_out matches the supplied PC input exactly after capture.; valid_out is asserted.
Forbidden: Do not inspect implementation internals.; Do not count reset behavior as new coverage.; Do not claim instruction routing, hold, flush, or priority behavior from this case.

## Publica — incremento 3

Behavior: With reset deasserted and flush low, an enabled rising edge captures instr_in unchanged and sets valid_out.
Coverage gap: Enabled capture and instruction routing: no passing public-port assertion verifies that instr_out captures instr_in.
Prerequisites: Asynchronous reset establishes the cleared entry.; Reset deassertion preserves the cleared entry.; Enabled capture of pc_in and valid_out is witnessed.
New factor: Instruction routing
Stimulus: Capture an assembler-produced legal instruction while enable is asserted, keeping the PC input distinguishable and fixed for the capture.
Support/witness path: Use asynchronous reset and reset deassertion to establish a known entry, then perform the enabled capture. Treat reset and PC routing only as support.
Public observations: instr_out equals the legal instruction supplied at instr_in.; valid_out is asserted.
Forbidden: Do not inspect implementation internals.; Do not use reserved, illegal, unallocated, or malformed instruction encodings.; Do not count reset behavior or PC routing as newly covered.

## Publica — incremento 4

Behavior: A synchronous flush clears the PC, instruction, and valid flag even when capture is disabled.
Coverage gap: Flush clears a valid entry when enable is disabled
Prerequisites: Enabled capture of a valid entry has passing public-port witnesses. Establish a valid entry within this case before testing the flush.
New factor: Flush clearing
Stimulus: An existing valid entry is present; flush is asserted while enable remains disabled.
Support/witness path: Support: establish a valid entry using enabled capture and confirm it through pc_out, instr_out, and valid_out. Do not count that capture as newly covered.
Public observations: After the flush is applied, pc_out is 0x00000000, instr_out is 0x00000013, and valid_out is 0.
Forbidden: Do not require internal signals or infer flush priority over enabled capture, asynchronous flush timing, or disabled hold behavior from this case.


## Publica — incremento 1

Behavior: A compressed instruction produces a link value equal to the current instruction address plus the 16-bit instruction length.
Coverage gap: Strategy section 6, link selection: no witness shows that the link address advances by the compressed instruction length when the instruction is marked compressed. Only the uncompressed link is currently witnessed.
Prerequisites: The uncompressed link for a direct unconditional jump is already witnessed by the passing test smoke_link_uncompressed.
New factor: compressed instruction length
Stimulus: A direct unconditional jump in its compressed form, keeping the same instruction address, offset, operands and class flags as the existing uncompressed link witness, so that only the instruction length differs.
Support/witness path: No support sequence is needed. The unit is combinational and the link output is directly observable after a short settling time.
Public observations: The link output equals the instruction address plus the compressed instruction length.
Forbidden: Do not access internals or add a clock or reset. Do not vary the instruction address, offset, operands or class flags relative to the existing witness. Do not add wraparound or halfword-aligned address cases, or a sweep over class flags. Do not claim coverage of taken or target behavior. Do not use reserved or malformed instruction encodings.

## Publica — incremento 2

Behavior: A direct unconditional jump asserts `taken`.
Coverage gap: Class-flag control of `taken`: no existing test asserts `taken`, so there is no evidence that a direct unconditional jump is reported as taken.
Prerequisites: The direct-jump input scenario is already driven through public ports and settles combinationally, as shown by the two passing link witnesses (uncompressed and compressed).
New factor: Unconditional assertion of `taken` by the direct-jump class flag
Stimulus: A single direct unconditional jump with the other class flags inactive and a branch condition selector and operands that would not satisfy a conditional branch, so that `taken` can only come from the jump class. All nine inputs are driven.
Support/witness path: No support sequence is needed. Drive the inputs, allow combinational settling, and read `taken` directly from its public port.
Public observations: `taken` is asserted for the direct jump.
Forbidden: Do not access internals or use a clock or reset. Do not count `link` or `target` as newly covered. Do not add conditional branch comparisons, indirect jumps, multiple class flags, reserved selector sweeps or randomized vectors.

## Publica — incremento 3

Behavior: With no control-transfer class selected, the unit does not signal a taken transfer.
Coverage gap: Class table row with no class flag asserted: taken must be 0. The suite has only observed taken as 1, so no test shows that the unit can leave a transfer not taken.
Prerequisites: The direct jump witness already shows taken asserted through the public port.
New factor: Absence of any control-transfer class
Stimulus: A non-control-transfer instruction context: all three class flags are deasserted. The selector, operands, address, offset and length indication stay as in the passing direct-jump taken witness, so the only change is that the jump class is removed.
Support/witness path: No support sequence is needed. The unit is combinational and taken is directly observable after a short settling time. The existing direct-jump test is the asserted-side reference.
Public observations: taken is deasserted
Forbidden: Accessing internal signals or hierarchy; Using a clock or reset; Using reserved selector codes; Asserting conditional-branch comparison outcomes; Counting target or link values as newly covered behavior; Repeating the direct-jump taken or link length relations with different literals

## Publica — incremento 4

Behavior: A direct unconditional jump drives target with the sum of the current instruction address and the offset.
Coverage gap: PC-relative target formation (target equals pc plus imm when is_jalr is deasserted). No test in the current suite observes the target output.
Prerequisites: The passing direct-jump witnesses already drive every input, classify the instruction as a direct jump and show taken asserted. The passing link witnesses already establish public-port sampling of 32-bit address outputs after combinational settling.
New factor: PC-relative target addition
Stimulus: A legal 32-bit direct jump with a nonzero positive offset. Choose the instruction address, offset and first register operand so that the PC-relative sum differs from the offset alone, the instruction address alone, the register-based sum and the link value. This exposes a wrong source selection. No wraparound, negative offset or odd result.
Support/witness path: No support sequence is needed. The unit is combinational and target is a public output, so drive all inputs, allow a nonzero settling time and sample target directly.
Public observations: target equals the instruction address plus the offset, modulo the 32-bit width.
Forbidden: Do not access internal signals. Do not use a clock or reset. Do not set is_jalr. Do not add wraparound, negative-offset, bit-zero or branch-condition variations. Do not count taken or link as newly covered. Do not use reserved funct3 encodings.


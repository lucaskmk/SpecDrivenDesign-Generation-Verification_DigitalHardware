## Publica — incremento 1

Behavior: Sequential next-PC selection when no jump or branch is requested.
Coverage gap: Sequential flow: with no control source selected, the PC advances to the next sequential address after reset is released. The current suite only shows that reset forces the PC to zero and has no witness of any clocked PC update.
Prerequisites: Asynchronous reset forcing the PC to zero, already witnessed by smoke_reset_forces_pc_to_zero.
New factor: Sequential PC advance on the rising clock edge.
Stimulus: Starting from the reset state, release reset and let the unit run sequentially with all control sources inactive, long enough to show that each update builds on the previous PC.
Support/witness path: Use the existing reset behavior only to establish a known starting PC. No other next-PC source or load sequence is needed, and reset is not counted as newly covered.
Public observations: pc stays at the reset value when reset is released, then advances by one instruction word per update. pc_plus4 equals the current pc plus four (modulo the 32-bit range) at every sample.
Forbidden: Do not assert any jalr, jal or branch behavior, control priority, wrap-around, input isolation between updates or falling-edge behavior. Do not access internal signals. Do not release reset coincident with a rising clock edge.

## Publica — incremento 2

Behavior: When only the register-relative jump control is active, the rising edge loads the PC from the base register operand plus the offset, and pc_plus4 follows the new PC.
Coverage gap: Register-relative jump source selection (priority row 1) has no witness. No passing case shows the next PC being taken from the base register operand. This is also the LOAD support transaction that later strategy cases depend on.
Prerequisites: Asynchronous reset drives the PC to zero (passing).; Sequential advance on rising edges with all controls inactive (passing).
New factor: Register-relative next-PC source selection
Stimulus: After a reset pulse, request only the register-relative jump, with a nonzero word-aligned base address far from the sequential successor and a zero offset. Keep the branch and PC-relative jump controls inactive, and apply a single update.
Support/witness path: Support only: use the already-witnessed reset to start from a known PC. The focal result is then read directly on pc and pc_plus4 after the update, so no further witness transaction is needed.
Public observations: pc equals the supplied base address after the rising edge.; pc_plus4 equals that address plus four after the same edge.
Forbidden: Do not use a nonzero offset, an odd target or bit-clearing checks.; Do not activate the branch or PC-relative jump controls, or test priority between sources.; Do not test wrap-around or negative offsets.; Do not add reset-hold or between-edge input stability checks.; Do not access internal signals.

## Publica — incremento 3

Behavior: A register-relative jump loads the PC with the base register value plus the immediate offset.
Coverage gap: Immediate addition in the register-relative target: the only jalr witness uses a zero immediate, so it cannot distinguish a target of base plus immediate from the base alone. PC-relative jump, taken and not-taken branches, priority, bit-0 clearing and wrap-around also remain without witnesses; this case is the least complex of those gaps.
Prerequisites: Asynchronous reset brings the PC to zero (passing witness).; A register-relative jump with zero immediate loads the base value into the PC on a rising edge (passing witness).; pc_plus4 equals pc plus four after an update (passing witness).
New factor: Nonzero immediate contribution to the register-relative target
Stimulus: After a reset, request only the register-relative jump, with a nonzero word-aligned base and a small, positive, nonzero, word-aligned immediate. The sum must not wrap and must differ from the base alone, the immediate alone and the sequential address. Keep the branch and PC-relative jump controls inactive, then apply one update.
Support/witness path: Support only: a reset pulse gives a known starting state through the public reset port. The focal result is directly visible on the PC output after the update, so no further witness transaction is needed.
Public observations: pc equals the base value plus the immediate after the rising edge.; pc_plus4 equals that new pc plus four.
Forbidden: Odd base or odd immediate, and any bit-0 clearing check.; Negative offsets or address wrap-around.; Activating the PC-relative jump or branch controls.; Priority or reset-hold checks.; Access to internal signals or hierarchy.; Reserved, illegal or malformed instruction encodings.

## Publica — incremento 4

Behavior: A register-relative jump forces bit 0 of the summed target to zero and preserves the other bits, including bit 1.
Coverage gap: Bit 0 of the register-relative (is_jalr) target is cleared only after the addition. The passing jalr cases use only even targets, so they cannot distinguish a masked result from an unmasked one.
Prerequisites: Asynchronous reset gives a known PC (passing witness); A rising edge with is_jalr loads the PC from rs1_data (passing witness); The register-relative target includes the addition of imm (passing witness)
New factor: Post-addition clearing of target bit 0
Stimulus: With only the register-relative jump selected, use an odd base value and an odd immediate whose sum has bit 1 set, so that clearing after the addition gives a different target from clearing an operand before it or also clearing bit 1.
Support/witness path: Support only: a reset pulse establishes a known PC. The focal transaction is one register-relative jump update, observed on the public PC outputs.
Public observations: After the rising edge, pc equals the summed target with only bit 0 cleared; pc_plus4 equals the observed target plus four
Forbidden: Internal signals or hierarchical access; Selecting is_jal or is_branch; Negative-offset, wrap-around or self-loop behavior; Exhaustive sweeps over bases or immediates; Counting the reset support step as new coverage


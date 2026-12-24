## Publica — incremento 1

Behavior: A read port addressing x0 returns zero even when an enabled pending write with nonzero data also targets x0.
Coverage gap: x0 invariance on the read path (T5 / edge case 'Read x0 while we = 1 and rd_addr = 0'): the suite only witnesses the bypass for a matching nonzero address. Nothing shows that address zero takes priority over an otherwise matching pending write.
Prerequisites: Combinational bypass of an enabled pending write to a matching nonzero address on read port 1, witnessed by test_bypass_smoke
New factor: Address-zero priority over the bypass match
Stimulus: With reset inactive and the clock held steady, present an enabled write of a nonzero value to register zero while read port 1 addresses register zero. Relative to the existing bypass scenario, only the matched register index changes, from nonzero to zero. No stored state or clock edge is needed.
Support/witness path: No support sequence is needed. The focal behavior is directly observable on rs1_data after a combinational settling time while the write is still pending.
Public observations: rs1_data is all zeros while the enabled nonzero write to register zero is pending and rs1_addr is zero
Forbidden: Accessing internal signals or the register array through hierarchy; Applying a clock edge or claiming evidence for commit or stored-state behavior; Asserting reset, or claiming evidence for reset clearing or reset masking of the bypass; Repeating the nonzero-address bypass check as the focal assertion; Sweeping registers, addresses or data values; Checking the contents of any nonzero register, which are unspecified before the first reset; Driving or checking metavalues

## Publica — incremento 2

Behavior: While rst is high, a read port addressing a nonzero register that matches an enabled pending write returns zero instead of the pending write data.
Coverage gap: Read priority 1 (T1, reset masking): no test drives rst high, so nothing shows that an active reset overrides a qualifying bypass. Commit and storage, reset clearing of stored state, write-enable qualification and port 2 selection also lack evidence, but they depend on prior state or route more than one value, so they are more complex.
Prerequisites: test_bypass_smoke: with rst low, an enabled pending write to a nonzero register is combinationally visible on a matching read port 1; test_x0_read_ignores_pending_write: a higher-priority read rule can force zero over a pending write, observed on read port 1
New factor: Active reset suppresses the combinational bypass
Stimulus: With the clock held steady low and all inputs defined, present an enabled write of a nonzero value to a nonzero register, with read port 1 addressing that same register and reset asserted. Relative to the passing bypass scenario, only the reset level changes. Let the combinational outputs settle before observing.
Support/witness path: No support sequence is needed: the focal behavior is directly observable on rs1_data. The existing bypass smoke test already shows that the same matching condition returns the pending data when reset is low, so a zero result here is attributable to reset.
Public observations: rs1_data is zero on all 32 bits while rst is high and the matching write is pending
Forbidden: Applying a rising clock edge or checking whether a write commits; Claiming that reset clears previously stored register contents; Releasing reset and checking the bypass or stored state afterwards; Using register zero as the read or write address, since zero would then not be attributable to reset; Using zero as the pending write data; Asserting port 2 behavior or port independence as new coverage; Accessing internal signals or the register array

## Publica — incremento 3

Behavior: A qualifying write to a nonzero register presented at a rising edge of clk is stored, and it remains readable from that register after we is deasserted.
Coverage gap: Rising-edge write commit and stored-state read (read priority 4, next-state priority 2; core of T7 and T8). All three passing tests are purely combinational with clk held low, so none shows that a register retains a written value.
Prerequisites: A pending write is combinationally visible on a matching read port (witnessed by test_bypass_smoke); x0 reads zero despite a pending write to x0, so a nonzero destination is needed (witnessed by test_x0_read_ignores_pending_write); Active reset forces a zero read, so rst must be inactive for the write and the read (witnessed by test_reset_masks_bypass)
New factor: Rising-edge commit of a write into register state
Stimulus: After a support reset has been applied and released, one enabled write of a distinguishable nonzero value to one ordinary nonzero register is held stable around a single rising clock edge. The write enable is then deasserted while a read port still addresses that register.
Support/witness path: Support only: the initial reset puts the register file in a defined state, and deasserting we after the edge removes the bypass so that the read port can only show the stored value. Neither reset clearing nor write-enable gating is counted as newly covered.
Public observations: With rst and we both inactive after the rising edge, the read port addressing the written register returns exactly the written 32-bit value
Forbidden: Accessing internal signals or the register array through the hierarchy; Checking the committed value only while we is still asserted, because the bypass could hide a missing commit; Changing rst, we, rd_addr or rd_data simultaneously with the rising edge; Checking register contents before the support reset has been applied; Adding focal assertions for reset clearing, falling-edge behavior, x0 writes, read-port independence or multiple registers; Sweeping registers, addresses or data values; Checking outputs while inputs contain metavalues

## Publica — incremento 4

Behavior: Read port 2 selects its result from its own address: when only rs2_addr matches a qualifying pending write, rs2_data returns rd_data even though rs1_addr does not match.
Coverage gap: Read port 2 has no evidence: no existing test checks rs2_data, so the T3 port-independence class and the T6 'match on port 2 only' class have no public-port witness.
Prerequisites: Combinational bypass of a pending write is witnessed on read port 1 by test_bypass_smoke; An x0 read returning zero is witnessed on read port 1 by test_x0_read_ignores_pending_write; Bypass visibility only while reset is inactive is supported by test_bypass_smoke and test_reset_masks_bypass
New factor: Result selection on read port 2 by rs2_addr
Stimulus: With reset inactive and the clock held at a steady low level, present an enabled write of a distinguishable nonzero value to a nonzero register. Point read port 2 at that destination and read port 1 at x0, so that only port 2 matches the pending write.
Support/witness path: No stored state or clock edge is needed. The already witnessed combinational bypass is the support mechanism that makes a known nonzero value observable on rs2_data. Holding port 1 at x0 is support that makes the two port addresses differ, and it is not counted as new coverage.
Public observations: After combinational settling, rs2_data equals the full 32-bit rd_data value
Forbidden: Accessing internal signals or the register array; Applying a rising clock edge or depending on stored register contents; Pointing read port 1 at the pending write destination; Repeating the port 1 bypass, x0, reset-masking or commit-retention checks as focal behavior; Sweeping addresses, data values or address pairs; Adding a second focal behavior such as write-enable gating, falling-edge insensitivity or reset clearing of stored state


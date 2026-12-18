## Publica — incremento 1

Behavior: Reset-cleared values persist after reset is released until a register is written.
Coverage gap: After reset is deasserted with no write, the cleared register values remain zero.
Prerequisites: The existing reset test establishes that reset clears the selected registers.
New factor: Retention of cleared values after reset deassertion.
Stimulus: Observe representative reset-cleared registers after reset deassertion, with writes disabled and the clock held away from a rising transition.
Support/witness path: Use the existing reset assertion behavior to establish cleared values; disable forwarding so the read outputs witness stored values rather than bypass data.
Public observations: All three read outputs remain zero after reset deassertion.
Forbidden: Do not inspect or require internal register state.; Do not count reset assertion or forwarding behavior as newly covered.; Do not add a write, test reset-write priority, or introduce another register-file behavior in this case.

## Publica — incremento 2

Behavior: An enabled write stores the selected full 32-bit value on a rising edge; before that edge, the selected register retains its prior value.
Coverage gap: An enabled register write becomes visible only after a rising clock edge.
Prerequisites: Known reset-cleared register state, established by the existing asynchronous reset witness.
New factor: Rising-edge-triggered register write
Stimulus: One enabled write of a distinctive 32-bit value to an ordinary nonzero register, with that register selected on one read port.
Support/witness path: Support: establish reset-cleared storage using the already-witnessed asynchronous reset and deassertion behavior. This support is not counted as new coverage.
Public observations: The selected read output retains its reset-cleared value before the write edge.; After the write edge, the selected read output returns the exact written 32-bit value.
Forbidden: Do not require or inspect implementation internals.; Do not infer independent read-port selection, bypass behavior, writable-f0 behavior, or reset-time write suppression from this case.; Do not add unrelated control conditions or additional focal behaviors.

## Publica — incremento 3

Behavior: A write to f0 is retained and returned by a read of f0; f0 is not hardwired to zero.
Coverage gap: Writable f0
Prerequisites: Reset-cleared register values persist after reset deassertion.; A selected register write becomes visible after a rising edge.
New factor: Writable f0
Stimulus: Write a nonzero full-word value to f0 and read f0 through one read port with forwarding disabled.
Support/witness path: Use the established reset-cleared state, then perform the single f0 write needed to observe the focal behavior. Do not count reset or the generic write timing behavior as new coverage.
Public observations: The selected read output returns the written value from f0.
Forbidden: Do not require access to internal register state.; Do not require observations through multiple read ports.; Do not add a zero-write, forwarding, or other independent behavior to this case.

## Publica — incremento 4

Behavior: A matching, enabled WB bypass immediately supplies the read-port value.
Coverage gap: Enabled matching WB bypass overrides the selected register’s stored value
Prerequisites: A register can be written on a rising edge.; The written value is visible through a read port.
New factor: Matching WB bypass precedence
Stimulus: A read port selects an initialized register while WB forwarding is enabled, its address matches that register, and forwarded data differs from the stored value.
Support/witness path: Support: write a representative register with a known value and use a public read to establish that stored value. Then apply the matching enabled forwarding inputs and observe the same read port.
Public observations: The selected read port returns the stored value before forwarding is applied.; With matching forwarding enabled, that port returns the distinct forwarded value without requiring a clock edge.
Forbidden: Do not require or inspect implementation internals.; Do not count the support write as new coverage.; Do not require exhaustive address enumeration.


## Publica — incremento 1

Behavior: The first read port returns zero when it selects x0 with reset inactive.
Coverage gap: Reading x0 during normal operation
Prerequisites: None; x0 is specified independently of prior register state.; The current suite witnesses only a zero first-port output for a nonzero index while reset is asserted.
New factor: x0 read during normal operation
Stimulus: Normal operation with writes disabled and the first read port selecting x0.
Support/witness path: None required.
Public observations: The first read output is zero after settling.
Forbidden: Accessing internal state; Assuming values of nonzero registers before reset; Counting an x0 write or second-port behavior as covered

## Publica — incremento 2

Behavior: An enabled write updates the selected nonzero register with the supplied value.
Coverage gap: An enabled write to a nonzero register has no public-port witness.
Prerequisites: Reset has a passing witness for a representative nonzero register on rs1_data.
New factor: Enabled write to a nonzero register
Stimulus: A representative nonzero destination, a matching first read index, and a distinct nonzero full-width write value.
Support/witness path: Use reset to establish the selected register's initial zero value, then permit normal operation. Use rs1_data to observe the write result; reset and readout are support, not newly covered behaviors.
Public observations: The selected register reads zero before the write.; After the enabled rising-edge write settles, rs1_data equals the supplied 32-bit value.
Forbidden: Inspecting internal state.; Adding independent reset, collision, preservation, or read-port coverage to this case.; Enumerating registers or data patterns.

## Publica — incremento 3

Behavior: The second read port reports the selected register's complete stored value.
Coverage gap: Reading a written nonzero register through rs2_data has no public-port witness.
Prerequisites: The suite observes zero on rs1_data during reset and for x0 during normal operation.; An enabled write to a representative nonzero register has a passing rs1_data witness.
New factor: Reading a written nonzero register through rs2_data
Stimulus: A representative nonzero register holding a distinctive nonzero value, selected by both read ports.
Support/witness path: Use the established enabled-write behavior to populate the register and use rs1_data to confirm its stored value. This support does not count as new coverage.
Public observations: rs1_data confirms the support value.; rs2_data equals that complete value.
Forbidden: Do not access internal state or assume an implementation structure.; Do not treat the support write as newly covered behavior.; Do not add independent-read, reset-priority, or write-timing assertions to this case.

## Publica — incremento 4

Behavior: A disabled write leaves the selected register unchanged.
Coverage gap: Disabled write to a nonzero register
Prerequisites: Reset provides a known zero value on the first read port.; An enabled write to a nonzero register has a public-port witness.
New factor: Write disabled
Stimulus: A reset-initialized nonzero register is selected for reading and as the destination, with nonzero write data presented and write enable disabled.
Support/witness path: Support: use reset to establish the initial value. With reset deasserted, sample the selected register before and after a rising edge while the write remains disabled.
Public observations: The first read port reports zero before and after the rising edge.
Forbidden: Accessing implementation internals; Counting the reset support sequence as new coverage; Adding unrelated preservation or read-port scenarios


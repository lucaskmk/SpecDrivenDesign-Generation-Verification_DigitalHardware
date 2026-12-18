## Publica — incremento 1

Behavior: An enabled write stores the complete value in its selected nonzero destination.
Coverage gap: Enabled write to a nonzero register
Prerequisites: The passing suite witnesses a zero read from a nonzero index while reset is asserted.
New factor: Storage of an enabled nonzero-register write
Stimulus: An enabled write of a nonzero 32-bit value to a representative nonzero register.
Support/witness path: Use reset to establish the destination's initial value, and select that destination on one public read port to observe the write.
Public observations: The selected read output equals the complete written value.
Forbidden: Do not inspect internal state or require CPU ports, bypass behavior, or unrelated preservation checks.

## Publica — incremento 2

Behavior: The second read port returns the complete value of its selected register.
Coverage gap: Reading a stored nonzero value through rs2_data
Prerequisites: Reset produces a zero read on rs1_data.; An enabled write can store a nonzero value in a nonzero register, as observed through rs1_data.
New factor: Nonzero register read through the second read port
Stimulus: A representative nonzero register containing a distinctive nonzero value is selected by the second read port.
Support/witness path: Use the already witnessed enabled nonzero-register write as support to establish the value; do not count that write as new coverage.
Public observations: rs2_data equals the complete value written to the selected register.
Forbidden: Accessing internal signals or state; Counting the support write as newly covered; Treating CPU-level bypass or pipeline behavior as observable through this entity

## Publica — incremento 3

Behavior: A write request with write_enable low leaves the selected register unchanged.
Coverage gap: A disabled write must not change a nonzero destination.
Prerequisites: Asserting reset produces a zero read from a representative nonzero register without waiting for an edge.; An enabled write to a representative nonzero register is observed on rs1_data.; A stored value can be selected asynchronously on rs2_data.; The observed write and read values are compared as complete 32-bit words.
New factor: Disabled write suppression
Stimulus: A reset-initialized nonzero destination with a disabled write request carrying a distinct nonzero value.
Support/witness path: Support: establish the destination's zero value using reset, then provide a rising-edge write opportunity with stable inputs. Read the same destination through a public read port.
Public observations: The selected destination remains zero after the disabled write opportunity.
Forbidden: Do not inspect internal state or require CPU integration ports.; Do not count reset or the read used for support as newly covered behavior.; Do not expand this case into preservation of other registers or write collisions.

## Publica — incremento 4

Behavior: Both asynchronous read outputs report the selected register’s stored value.
Coverage gap: Both read ports simultaneously selecting the same nonzero register.
Prerequisites: Reset produces zero on rs1_data for a selected nonzero register.; An enabled write to a nonzero register is observable on rs1_data.; rs2_data can read a stored nonzero value after its index changes.; A disabled write leaves an initially zero destination unchanged.
New factor: Simultaneous same-register selection on both read ports.
Stimulus: Both read ports select the same representative nonzero register containing a nonzero value.
Support/witness path: Support: reset the component and use an enabled write to populate the selected register. The write is setup, not newly covered behavior.
Public observations: After settling, rs1_data equals the stored value.; After settling, rs2_data equals the same stored value.
Forbidden: Do not inspect internal state or require CPU-level ports.; Do not add unrelated preservation, reset-priority, or write-timing assertions.


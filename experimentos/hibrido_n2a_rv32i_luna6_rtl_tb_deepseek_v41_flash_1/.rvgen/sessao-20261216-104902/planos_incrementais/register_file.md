## Publica — incremento 1

Behavior: At a rising edge with reset deasserted and rd_write='0', the selected register retains its reset-established zero value.
Coverage gap: An enabled write with rd_write='0' does not modify its selected nonzero register.
Prerequisites: A reset-established zero value at the selected destination.
New factor: rd_write='0' suppresses a write at the active edge.
Stimulus: Use a representative nonzero destination, present nonzero write data with the write enable inactive, and observe the destination afterward.
Support/witness path: Use the public reset input to establish the destination's zero baseline, then deassert reset. Treat the baseline observation as support only; do not count reset retention as newly covered.
Public observations: The selected destination reads zero after the disabled write attempt.
Forbidden: Do not inspect internal registers or hierarchy.; Do not claim coverage of enabled writes, write replacement, write timing, or asynchronous read selection from this case.

## Publica — incremento 2

Behavior: An enabled write stores the supplied value in the selected nonzero register.
Coverage gap: Enabled write to a nonzero destination
Prerequisites: A known zero baseline for the selected register is already witnessed by the passing reset and disabled-write cases.
New factor: Enabled write acceptance
Stimulus: Exercise an enabled write to a representative nonzero register and observe that register through a read port.
Support/witness path: Use reset to establish the known baseline, then use the enabled write and a public read of its destination to witness the focal behavior. Treat reset and read selection as support, not newly covered behavior.
Public observations: The selected register's read output presents the written value.
Forbidden: Do not require internal state or hierarchy access.; Do not claim coverage of write replacement, input sampling between edges, independent reads, address boundaries, or reset-time write suppression.

## Publica — incremento 3

Behavior: A read port asynchronously presents the value selected by its address.
Coverage gap: Asynchronous read selection: a read output has not been shown to follow a changed address without an intervening clock edge.
Prerequisites: Reset establishes a known zero baseline.; An enabled write to a nonzero register is already witnessed.
New factor: Asynchronous read selection
Stimulus: After establishing a nonzero stored value, change one read-port address from a zero-valued register to that register without an intervening clock edge.
Support/witness path: Support only: use reset and an enabled write to a representative nonzero register to establish its stored value; select x0 on the focal read port before selecting the written register.
Public observations: The focal read output is zero while selecting x0.; Without an intervening clock edge or write, the focal read output changes to the stored nonzero value when its address selects that register.
Forbidden: Do not require implementation internals.; Do not count the support reset or write as newly covered behavior.; Do not combine this case with independent simultaneous reads, x31 boundary coverage, write replacement, write timing, or reset suppression.

## Publica — incremento 4

Behavior: After a second enabled write to the same destination, reads return the second full 32-bit value.
Coverage gap: A later enabled write to the same nonzero register replaces its previously stored 32-bit value.
Prerequisites: An enabled write to a nonzero register has a passing witness.; Asynchronous readback of a written register has a passing witness.
New factor: Full-value replacement
Stimulus: Write one distinct 32-bit pattern to a representative nonzero register, then write a different 32-bit pattern to that same register.
Support/witness path: Use reset and an initial enabled write as support to establish a prior value. The second enabled write is the focal behavior.
Public observations: After the second write, select the destination on a read port and verify its output equals the second pattern rather than the prior value.
Forbidden: Do not require internal register or hierarchy access.; Do not treat the supporting initial write as newly covered behavior.; Do not add unrelated address, reset, or read-port cases.


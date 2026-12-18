## Publica — incremento 1

Behavior: A byte load with unsigned extension preserves the selected byte and fills the upper result bits with zeros.
Coverage gap: Unsigned extension of a byte whose sign bit is set.
Prerequisites: The passing suite witnesses selection of a distinguishable byte at address offset one and sign extension when its sign bit is set.
New factor: Unsigned byte extension.
Stimulus: A byte load using the same data and address as the passing signed-byte case, with unsigned extension selected.
Support/witness path: The existing signed-byte test is the support witness; it is not newly covered by this case.
Public observations: The result contains the selected byte in its low eight bits and zeros in its upper 24 bits.
Forbidden: Do not vary the data, address, or width relative to the existing case. Do not inspect internal signals or require a clock or reset.

## Publica — incremento 2

Behavior: An unsigned byte load selects the byte identified by address_low in little-endian order.
Coverage gap: Byte selection when the address changes.
Prerequisites: Unsigned extension of a selected byte already has a passing public-port witness.
New factor: Byte-address selection.
Stimulus: Use the existing distinguishable-byte word and unsigned byte-load controls, selecting its highest-addressed byte instead of the previously tested byte.
Support/witness path: The existing unsigned byte test supplies the baseline at the original address; it is support, not new coverage.
Public observations: After combinational propagation, result contains the newly selected byte zero-extended to the output width.
Forbidden: Do not require internal signals, a clock, reset, exhaustive address enumeration, or coverage of other load widths in this case.

## Publica — incremento 3

Behavior: A signed byte load extends a clear sign bit with zeros.
Coverage gap: Signed byte extension when the selected byte's sign bit is clear.
Prerequisites: A signed byte with its sign bit set is observed with sign extension.; Unsigned byte extension and byte-address selection have public-port witnesses.
New factor: Clear selected sign bit in a signed byte load
Stimulus: A signed byte load at the previously witnessed byte lane, with the selected byte's sign bit clear.
Support/witness path: Use the existing signed-byte scenario as support, preserving its controls and all data bits except the selected byte's sign bit.
Public observations: After combinational propagation, result contains the selected byte in its low bits and zeros in all higher bits.
Forbidden: Accessing internal signals; Requiring a clock or reset; Counting the support scenario as newly covered

## Publica — incremento 4

Behavior: Selecting the reserved width yields a zero result.
Coverage gap: Reserved width produces zero for a nonzero input.
Prerequisites: Passing tests witness signed and unsigned byte extension, byte address selection, and the signed-byte sign-bit transition. Halfword, word, and reserved-width behavior remain unwitnessed.
New factor: Reserved-width zero result
Stimulus: Use the existing unsigned-byte scenario with distinct input bytes, then change only the width to the reserved selector.
Support/witness path: The existing byte selection is support for observing the effect of changing width; it is not newly covered.
Public observations: Check the existing nonzero byte result as support, then check that result is zero for the reserved width.
Forbidden: Do not inspect internals, introduce a clock or reset, or claim coverage of reserved-width independence from other inputs.


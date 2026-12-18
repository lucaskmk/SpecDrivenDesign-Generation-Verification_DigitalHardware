## Publica — incremento 6

Behavior: An aligned SW presents the word-width indication on data_width.
Coverage gap: Word-store data-width indication has no public-port witness.
Prerequisites: The suite observes PC zero while reset is asserted.; The suite observes sequential advancement for a standard-length ADDI.; The suite observes SW write-enable assertion outside reset and suppression during reset.; The suite observes write-enable suppression for ADDI.
New factor: Word-store width selection
Stimulus: A legal aligned SW using the zero register as both address base and source, outside reset.
Support/witness path: None; the focal behavior is directly visible on the public data bus.
Public observations: data_write is asserted for the store.; data_width indicates a word.
Forbidden: Do not inspect internal signals or hierarchy.; Do not treat the store address or source-data value as newly covered.; Do not use illegal or malformed instruction encodings.

## Publica — incremento 7

Behavior: A falling clock transition must not advance the current instruction.
Coverage gap: PC preservation on a falling clock transition outside reset
Prerequisites: The suite witnesses the reset PC through instr_addr.; The suite witnesses standard sequential PC advancement on a rising transition.; The suite witnesses that reset deassertion alone does not advance the PC.
New factor: Falling-transition PC preservation
Stimulus: A legal standard-width sequential arithmetic-immediate instruction following reset release.
Support/witness path: Use reset to establish the initial PC, then release reset with the clock high so the first post-reset transition is falling. No register or memory witness is needed.
Public observations: instr_addr remains at the initial PC across the falling transition.
Forbidden: Accessing internal signals or hierarchy.; Counting support behavior as newly covered.; Using illegal or reserved instruction encodings.; Inferring preservation of all architectural state from the PC observation alone.

## Publica — incremento 8

Behavior: A store using x0 as its base presents its positive offset as the byte address.
Coverage gap: Effective-address generation for an aligned word store with a nonzero immediate.
Prerequisites: The suite witnesses reset PC, reset release without immediate PC advancement, a falling edge preserving PC, and sequential advancement for a standard instruction.; The suite witnesses store suppression during reset, word-store write enable outside reset, word width, and write suppression for an ADDI.
New factor: Nonzero store immediate in effective-address generation.
Stimulus: A legal aligned word store using x0 as its base and source, with a positive nonzero aligned immediate.
Support/witness path: Use reset to establish the architectural zero base. The store request itself is the public witness; no memory commit is needed.
Public observations: The store request is asserted.; The byte address equals the store immediate.
Forbidden: Do not inspect internal signals or state.; Do not claim coverage of nonzero register operands, negative or wrapping addresses, or memory commits.; Do not add unrelated width, data, trap, or control-flow assertions.

## Publica — incremento 9

Behavior: A legal byte store presents byte width on the data interface.
Coverage gap: Byte-store width selection
Prerequisites: The suite witnesses reset PC and reset-time store suppression.; The suite witnesses store enable outside reset and word-store width.; The suite witnesses sequential PC advancement, reset release without execution, and falling-edge PC preservation.
New factor: Byte-store width selection
Stimulus: A legal uncompressed byte store with zero base, zero source, and zero displacement outside reset.
Support/witness path: Support: establish reset state and present the store through the instruction port. No prior register setup or memory commit is needed.
Public observations: data_write is asserted during the store.; data_width indicates byte width.
Forbidden: Accessing internal signals or hierarchy.; Using illegal, reserved, or malformed instruction encodings.; Treating support behavior as newly covered.; Adding assertions unrelated to the byte-store width witness.


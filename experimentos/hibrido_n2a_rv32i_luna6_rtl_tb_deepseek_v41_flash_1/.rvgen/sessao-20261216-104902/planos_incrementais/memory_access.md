## Publica — incremento 1

Behavior: A recognized word load selects word access width.
Coverage gap: Load decode and width: word-load access-width selection.
Prerequisites: none
New factor: Word-load access-width selection.
Stimulus: Use the existing load-mode, word-load selector scenario with other inputs held fixed; observe the access-width output.
Support/witness path: 
Public observations: data_width indicates word access.
Forbidden: Do not require implementation internals.; Do not add a clock or reset sequence.

## Publica — incremento 2

Behavior: For a recognized word load, load_data equals read_data regardless of the effective address low bits.
Coverage gap: Word-load data pass-through: no current public-port assertion checks that a recognized word load returns the complete read_data unchanged.
Prerequisites: A recognized word-load selector is already witnessed by the passing word-load width case.
New factor: Word-load data pass-through.
Stimulus: Use the recognized word-load selector with a non-symmetric read word and an effective address having nonzero low bits.
Support/witness path: Reuse the recognized word-load scenario from lote-001-caso-01; its width assertion is support evidence only, not newly covered behavior.
Public observations: Assert load_data equals the complete read_data word.
Forbidden: Do not inspect implementation internals.; Do not assert unrelated outputs as additional coverage.

## Publica — incremento 3

Behavior: In load mode, the LB selector produces byte access width.
Coverage gap: Recognized LB selector decoding to byte access width
Prerequisites: A public witness already confirms the recognized LW selector produces word access width.; No state or additional support behavior is required.
New factor: LB selector decoding to byte access width
Stimulus: Use a recognized byte-load selector in load mode.
Support/witness path: None; this is a combinational behavior directly observable through the public interface.
Public observations: data_width indicates byte access.
Forbidden: Do not inspect implementation internals.; Do not include invalid or malformed selector encodings.; Do not claim byte selection or sign extension as covered by this case.

## Publica — incremento 4

Behavior: With is_store asserted and funct3 selecting SB, data_write is asserted and data_width selects byte access.
Coverage gap: Recognized SB store decode: no passing public-port witness shows that store mode with the SB selector asserts write enable and selects byte width.
Prerequisites: The existing LB case witnesses the same selector in load mode.
New factor: Store mode
Stimulus: Use a recognized SB selector in store mode and observe its store-decode outputs.
Support/witness path: Use the already-passing LB selector-width case as support for recognition of the shared funct3 selector; do not count its behavior as new coverage.
Public observations: data_write is asserted.; data_width selects byte access.
Forbidden: Do not inspect implementation internals.; Do not assert store-data routing or load-output behavior; those are not the focal behavior.; Do not add other store selectors or invalid encodings to this case.


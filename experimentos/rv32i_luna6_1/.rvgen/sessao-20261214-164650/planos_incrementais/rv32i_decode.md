## Publica — incremento 1

Behavior: LB asserts reg_write, selects the load-data writeback source and byte width, and leaves load_unsigned deasserted.
Coverage gap: Signed byte-load decode (LB), specifically the required deassertion of load_unsigned while retaining byte-load controls.
Prerequisites: The passing LBU case witnesses byte-load classification, load-data writeback selection, and byte width.
New factor: Signed byte-load extension control.
Stimulus: A legal LB instruction using the same operand and immediate fields as the existing LBU witness.
Support/witness path: None required; the focal control is directly observable on the public outputs. The existing LBU witness is context only, not new coverage.
Public observations: {'reg_write': '1', 'mem_write': '0', 'alu_a_pc': '0', 'alu_b_imm': '1', 'alu_op': '0000 (ADD)', 'wb_sel': '01 (load data)', 'branch': '0', 'jump': '0', 'jalr': '0', 'data_width': '00 (byte)', 'load_unsigned': '0'}
Forbidden: Do not assert load data or sign-extension results; they are not observable through this component.; Do not require internal signals or enumerate additional load forms.

## Publica — incremento 2

Behavior: LH selects halfword data width.
Coverage gap: Signed halfword load (LH) width selection
Prerequisites: Passing LB and LBU cases establish byte-load decoding.
New factor: Halfword data-width selection
Stimulus: Use a legal LH instruction and observe its decoded data width.
Support/witness path: 
Public observations: data_width is the halfword selector.
Forbidden: Do not infer load-data extension behavior from this decoder.; Do not require internal signals or test unsupported instruction encodings.

## Publica — incremento 3

Behavior: A legal LUI instruction selects the U-type immediate writeback source.
Coverage gap: LUI U-type-immediate writeback selection has no public-port witness.
Prerequisites: none
New factor: U-type-immediate writeback selection
Stimulus: Apply a legal LUI instruction and check that its writeback selector is the U-type-immediate source.
Support/witness path: 
Public observations: wb_sel is 0x3.
Forbidden: Do not inspect implementation internals.; Do not assert the selected writeback value or any other consumer behavior.

## Publica — incremento 4

Behavior: A legal LHU instruction selects halfword width and asserts the load_unsigned control.
Coverage gap: LHU: the unsigned halfword-load decode is not yet witnessed.
Prerequisites: LBU provides a passing witness for unsigned-load selection.; LH provides a passing witness for halfword width and signed-load selection.
New factor: Unsigned-extension control for a halfword load.
Stimulus: Apply a legal LHU instruction using a nonzero destination register and a register-based address.
Support/witness path: None; the instruction directly exposes the focal decode behavior.
Public observations: Check every declared output: register write enabled; memory write disabled; PC operand selection disabled; immediate operand selection enabled; ALU operation ADD; writeback source load data; branch, jump, and JALR disabled; data width halfword; load_unsigned asserted.
Forbidden: Do not inspect implementation internals.; Do not claim to observe load data or its zero-extension result.; Do not add another load form or unsupported instruction encoding to this case.


## Publica — incremento 1

Behavior: With a fixed asymmetric pair of distinguishable normal floating-point operands (opposite signs, distinct magnitudes, non-zero fractions, primary operand within representable integer range) and a fixed valid rounding mode, each op selector value drives exclusively its specified operation on result and the corresponding fflags output, and the reserved op value drives zero on both result and fflags.
Coverage gap: Operation decode across all defined op selector values (Strategy 1: operation selection and reserved op behavior with fixed asymmetric operands)
Prerequisites: Combinational evaluation of input ports and basic sign-negation output observation on result (test_fpu_conv_cmp_smoke)
New factor: Operation selection across all op selector values
Stimulus: Hold primary operand, secondary operand, and rounding mode fixed at a single asymmetric nominal configuration of distinct normal values with opposite signs and primary operand within integer range, and sweep only the op input across all valid and reserved selector values.
Support/witness path: Direct combinational driving of inputs a, b, op, and rm with direct observation of outputs result and fflags after combinational propagation.
Public observations: result equals the expected operation output for every defined op selector value; fflags equals the expected exception flag vector for every defined op selector value; reserved op selector value produces zero on both result and fflags
Forbidden: Do not vary rm or operand classes during the op sweep; Do not inspect internal signals or hierarchy; Do not choose symmetric or zero-valued operands that mask operand-routing bugs

## Publica — incremento 2

Behavior: For the classification operation, classify every IEEE-754 binary32 operand category on the primary input into its exact one-hot ten-bit mask in the low bits of result with upper bits cleared and zero exception flags, independent of NaN sign or non-zero payload distribution.
Coverage gap: FCLASS.S operand classification across all ten IEEE-754 binary32 classes (infinities, subnormals, signed zeros, normals, signaling NaNs, and quiet NaNs)
Prerequisites: Operation decoding for FCLASS.S on a negative normal operand under default rounding mode is already verified by test_fpu_conv_cmp_op_decode.
New factor: IEEE-754 binary32 operand-class discrimination across all ten FCLASS.S categories
Stimulus: Hold the operation selector on FCLASS.S with the default rounding mode and a fixed distinguishable secondary operand, while driving the primary operand through one representative of each of the ten IEEE-754 binary32 classes: negative infinity, negative normal, negative subnormal, negative zero, positive zero, positive subnormal, positive normal, positive infinity, signaling NaN across signs and fraction payload bit positions, and quiet NaN across signs and fraction payload bit positions.
Support/witness path: Direct combinational observation on the public result and fflags output ports after driving the public inputs (no support sequence required).
Public observations: Assert that result equals the unique one-hot ten-bit class mask zero-extended to thirty-two bits for each operand class and that fflags remains all zero across every class including signaling and quiet NaNs.
Forbidden: Do not inspect internal signals, do not vary rounding mode or test other operations in this case, and do not enumerate redundant normal values within the same class.

## Publica — incremento 3

Behavior: Verify that FSGNJ.S, FSGNJN.S, and FSGNJX.S produce the exact IEEE-754 sign bit specified by each operation across all four combinations of primary and secondary operand sign bits while preserving the primary operand's exponent and fraction bits unmodified (including subnormal and non-canonical NaN payloads) and keeping all exception flags cleared.
Coverage gap: Sign-injection operation sign matrix and payload preservation (FSGNJ.S, FSGNJN.S, FSGNJX.S across all four input sign combinations without NaN canonicalization)
Prerequisites: test_fpu_conv_cmp_op_decode (confirms operation selection for FSGNJ.S, FSGNJN.S, and FSGNJX.S on a single asymmetric normal sign pair); test_fpu_conv_cmp_fclass_categories (confirms operand bit-pattern classification across normal, subnormal, signaling NaN, and quiet NaN payloads)
New factor: All four input sign-bit combinations across the sign-injection operations with distinguishable subnormal and non-canonical NaN payloads
Stimulus: Drive the sign-injection operations FSGNJ.S, FSGNJN.S, and FSGNJX.S with operand pairs covering all four combinations of primary and secondary sign bits, using distinguishable non-zero magnitude payloads where the primary and secondary magnitudes differ, across normal, subnormal, non-canonical signaling NaN, and non-canonical quiet NaN payloads under a fixed valid rounding mode.
Support/witness path: Direct combinational drive on public input ports (a, b, op, rm) and direct observation on public output ports (result, fflags); no multi-cycle support sequence is required.
Public observations: result sign bit matches b's sign bit for FSGNJ.S, inverted b's sign bit for FSGNJN.S, and XOR of a's and b's sign bits for FSGNJX.S across all four sign combinations; result lower thirty-one bits match a's lower thirty-one bits bit-for-bit without subnormal flushing or NaN canonicalization; fflags remains zero across all sign-injection vectors including signaling and quiet NaN operands
Forbidden: Do not inspect internal signals or hierarchy outside the declared ports of fpu_conv_cmp; Do not test rounding modes, float-to-integer or integer-to-float conversions, comparisons, or min/max selection in this case; Do not reuse identical magnitudes for primary and secondary operands that would mask operand-swap or payload-routing errors

## Publica — incremento 4

Behavior: Non-rounding operations (FSGNJ.S, FSGNJN.S, FSGNJX.S, FMIN.S, FMAX.S, FEQ.S, FLT.S, FLE.S, FCLASS.S, FMV.X.W, FMV.W.X) ignore the rm port and produce identical result and fflags outputs across all eight rounding-mode selections, including reserved modes.
Coverage gap: Operation Decode: rounding-mode invariance across all valid and reserved rm encodings for all non-rounding operations
Prerequisites: Operation decode across all operation encodings with fixed asymmetric normal operands under the default rounding mode (lote-001-caso-01.py).
New factor: Rounding-mode invariance of non-rounding operations
Stimulus: Hold the primary and secondary inputs at fixed asymmetric normal floating-point operands with distinct magnitudes and opposite signs, and drive each non-rounding operation across all eight valid and reserved rounding-mode selections.
Support/witness path: Direct combinational observation through the public result and fflags ports; no support sequence is needed.
Public observations: On the public result and fflags ports, every non-rounding operation produces the exact baseline result and zeroed exception flags identically for every rounding-mode selection.
Forbidden: Do not include rounding conversion operations, reserved operation encodings, operand class variations such as NaNs, infinities, subnormals, or signed zeros, or single-operand secondary-input invariance; do not access internal signals.


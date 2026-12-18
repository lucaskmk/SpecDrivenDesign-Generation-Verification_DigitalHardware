## Publica — incremento 1

Behavior: Combinational selection among all seven RV32F add, subtract, multiply, and fused multiply-add variants plus canonical quiet NaN output on the reserved operation encoding, using exact finite normal operands.
Coverage gap: Operation decoding across all eight operation selector encodings (FADD.S, FSUB.S, FMUL.S, FMADD.S, FMSUB.S, FNMSUB.S, FNMADD.S, and the reserved encoding) under default round-to-nearest ties-to-even mode.
Prerequisites: Combinational FADD.S execution on finite normal operands under round-to-nearest ties-to-even mode (witnessed by test_fpu_fma_add_smoke).
New factor: operation selector decoding across all eight operation encodings
Stimulus: Drive distinguishable exact finite normal operands on inputs a and b together with a nonzero exact finite normal operand on input c while holding the rounding mode at round-to-nearest ties-to-even, exercising each of the seven valid arithmetic operations and the reserved operation encoding so every encoding yields a distinct expected outcome.
Support/witness path: Direct combinational propagation from input ports a, b, c, op, and rm to output ports result and fflags.
Public observations: Output port result matches the exact IEEE-754 binary32 result for each of the seven valid operations and canonical quiet NaN for the reserved operation encoding.; Output port fflags equals zero for all exact finite normal operations and the reserved operation encoding.
Forbidden: Do not vary the rounding mode away from round-to-nearest ties-to-even.; Do not introduce subnormals, infinities, NaNs, overflow, or underflow.; Do not access internal signals or undeclared ports.

## Publica — incremento 2

Behavior: Verify that for FADD.S, FSUB.S, and FMUL.S, operand c is completely ignored so that result and fflags depend solely on operands a and b and never propagate NaN, infinity, or invalid-operation flags from c.
Coverage gap: Inactive third-operand isolation for two-operand operations (FADD.S, FSUB.S, FMUL.S) under special values on operand c
Prerequisites: Operation decoding across all op encodings in round-to-nearest-even mode (verified by test_fpu_fma_op_decoding)
New factor: Inactive third-operand isolation across two-operand operations
Stimulus: Scenario class: hold rounding mode at round-to-nearest-even and supply exact normal finite values on operands a and b across the two-operand operations (FADD.S, FSUB.S, FMUL.S), while varying the inactive operand c over zero, a nonzero finite number, positive infinity, a quiet NaN, and a signaling NaN.
Support/witness path: Direct combinational observation through the public ports a, b, c, op, rm, result, and fflags without any prior state or support sequence.
Public observations: result equals the exact two-operand arithmetic result of a and b identical to the c-zero baseline; fflags remains all-zero even when inactive operand c is signaling NaN, quiet NaN, or infinity
Forbidden: Do not reference internal signals or architecture details; Do not vary rounding mode or test active-operand NaN/infinity precedence in this case; Do not test reserved op or reserved rm encodings here

## Publica — incremento 3

Behavior: For finite normal operands producing inexact intermediate magnitudes across FADD.S, FMUL.S, and FMADD.S, the rounding mode input (rm) selects the IEEE 754-2008 rounding rule for both positive and negative results across even/odd halfway ties and residuals below or above half an ulp, asserting only the inexact flag (NX) on valid modes and returning the canonical quiet NaN with zero flags on reserved rm encodings.
Coverage gap: Rounding mode selection (rm) across all valid rounding modes (RNE, RTZ, RDN, RUP, RMM) and reserved rm encodings for inexact finite results
Prerequisites: Operation decoding across all eight op encodings in RNE mode (lote-001); Operand c isolation for two-operand operations FADD.S, FSUB.S, and FMUL.S (lote-002)
New factor: Rounding mode (rm) selection
Stimulus: Drive fixed finite normal operand pairs and triples across FADD.S, FMUL.S, and FMADD.S while sweeping every valid rounding mode (RNE, RTZ, RDN, RUP, RMM) and every reserved rounding mode selector, covering both positive and negative results in four rounding cases: exact halfway tie with an even least-significant significand bit, exact halfway tie with an odd least-significant significand bit, nonzero residual strictly below half an ulp, and residual strictly above half an ulp.
Support/witness path: Direct combinational application of a, b, c, op, and rm with direct observation of result and fflags.
Public observations: result equals the exact single-rounded binary32 output for each combination of sign, tie parity, residual magnitude, and valid rounding mode across FADD.S, FMUL.S, and FMADD.S; fflags asserts only the inexact bit (NX) with NV, DZ, OF, and UF cleared for every inexact valid rounding mode case; result equals the canonical quiet NaN and fflags is all zeros for all three reserved rounding mode encodings
Forbidden: Do not test subnormal operands/results, tininess/underflow (UF), overflow (OF), signed-zero rules, or invalid operation (NV) cases; Do not test FMA deep cancellation beyond 24 product bits or intermediate product overflow/underflow absorption; Do not reference internal signals, clock edges, or Python/Cocotb constructs

## Publica — incremento 4

Behavior: Verify IEEE 754-2008 binary32 signed-zero result sign selection across all five valid rounding modes (RNE, RTZ, RDN, RUP, RMM) for FMUL.S zero products, same-effective-sign zero combinations, opposite-effective-sign zero combinations, and exact cancellation of nonzero finite operands, with all exception flags cleared.
Coverage gap: Signed-zero result sign rules for zero operands and exact finite cancellation across valid rounding modes (Test strategy item 5)
Prerequisites: Operation decoding across FADD.S, FSUB.S, FMUL.S, and FMA operations; Valid rounding mode selection across RNE, RTZ, RDN, RUP, and RMM
New factor: Signed-zero output sign selection across valid rounding modes
Stimulus: Drive combinational operand scenarios on ports a, b, c, op, and rm across all five valid rounding modes (RNE, RTZ, RDN, RUP, RMM): FMUL.S with signed zeros multiplied by nonzero finite operands or another signed zero; FADD.S and FSUB.S combining two signed zeros with identical effective signs; FADD.S, FSUB.S, and FMA combining effective zeros with opposite signs; and exact cancellation of nonzero finite operands in FADD.S, FSUB.S, and FMA.
Support/witness path: Direct combinational observation of public output ports result and fflags while driving public input ports a, b, c, op, and rm.
Public observations: Public output result yields the sign XOR of inputs for FMUL.S zero products across all valid rounding modes.; Public output result preserves the common effective sign for same-sign zero addition or subtraction across all valid rounding modes.; Public output result yields negative zero under RDN and positive zero under RNE, RTZ, RUP, and RMM for opposite-effective-sign zero combinations and exact cancellation of nonzero finite operands.; Public output fflags remains zero across all signed-zero scenarios.
Forbidden: Do not access internal signals, hierarchy, or non-port state.; Do not mix overflow, subnormal underflow, infinity, or NaN operands into this case.; Do not test reserved op or invalid rm encodings already covered.; Do not repeat inexact normal rounding cases already covered.


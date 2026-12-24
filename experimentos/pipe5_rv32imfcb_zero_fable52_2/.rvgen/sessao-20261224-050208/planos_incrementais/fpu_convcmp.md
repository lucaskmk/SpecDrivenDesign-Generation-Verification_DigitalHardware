## Publica — incremento 1

Behavior: When FMV.X.W is selected, result equals operand a unchanged across all 32 bits, including a signaling-NaN pattern that must not be canonicalized, and flags are all zero.
Coverage gap: Raw move FMV.X.W (group 0x70, funct3 000): no test yet shows that operand a is copied bit for bit to result with all flags clear. The only passing case is the FSGNJ.S smoke case in the sign-injection group.
Prerequisites: Combinational drive-and-settle observation of result and flags through the public ports, already witnessed by the passing FSGNJ.S smoke case. No prior state or other operation is needed.
New factor: Selection of the FMV.X.W raw-copy path from operand a.
Stimulus: One combinational scenario selecting the FMV.X.W operation, with operand a holding a signaling-NaN bit pattern with a non-trivial payload. Operand b and the integer operand hold mutually distinct non-zero junk patterns that also differ from a. The rounding-mode input is non-zero and the rs2 field is zero. No clock is involved.
Support/witness path: None required. The focal behavior is directly observable on the result and flags output ports after the inputs settle.
Public observations: result equals the full 32-bit pattern driven on a, with the signaling-NaN payload and sign preserved and no quiet bit forced. flags is all zero, with the invalid and inexact bits clear and the three middle bits zero. result matches neither the b junk pattern nor the integer-operand junk pattern.
Forbidden: Do not read or reference internal signals or the fp_round instance (r_sign, r_exp, r_sig, r_result, r_flags, u_round.*). Do not use a clock or reset. Do not use unselected or reserved selector encodings. Do not combine with FCLASS.S, FMV.W.X, or any conversion or comparison operation in this case. Do not check only one of the two outputs. Do not drive metavalues.

## Publica — incremento 2

Behavior: When the FMV.W.X operation is selected, result equals int_in copied bit for bit across all 32 bits and flags are all zero, whatever the values of a, b and rm.
Coverage gap: FMV.W.X raw move (Test strategy item 18, second half): no test yet witnesses the integer operand int_in as the source of result. The two passing tests (FSGNJ.S and FMV.X.W) both take result only from the FP operands.
Prerequisites: Combinational drive-and-observe on the public ports is witnessed by the FSGNJ.S smoke test. A bit-exact raw copy with zero flags and no NaN canonicalization is witnessed by the approved FMV.X.W case. Distinguishable junk on unused inputs is already used in both passing tests.
New factor: Routing of the integer operand int_in to result as a raw 32-bit copy
Stimulus: Select the FMV.W.X operation (legal source form: fmv.w.x with an FP destination and an integer source). Drive int_in with a single pattern that, read as binary32, is a signaling NaN with a non-trivial payload and the sign bit set, so that any canonicalization or integer-to-float conversion would visibly change it. Drive a and b with two junk patterns that are non-zero, different from each other and different from int_in. Drive rm with a non-zero legal rounding mode. Let the outputs settle with no clock activity.
Support/witness path: None needed. The focal behavior is directly observable on the result and flags output ports in a single combinational evaluation.
Public observations: result equals the driven int_in pattern in full: sign bit, exponent field, quiet bit and payload are all unchanged. result differs from the a junk, from the b junk and from the canonical NaN. flags is all zero, with NV clear, NX clear and the three middle flag bits clear.
Forbidden: Do not read any internal signal or the fp_round instance (r_sign, r_exp, r_sig, r_result, r_flags, u_round.*). Do not use a clock or reset. Do not drive int_in equal to a or b. Do not use zero or an otherwise ambiguous pattern for int_in. Do not sweep patterns, rounding modes or selector fields. Do not use unselected or illegal selector encodings. Do not re-assert FMV.X.W or FSGNJ.S behavior. Do not check only one of the two outputs.

## Publica — incremento 3

Behavior: With the FCLASS.S selector (same group as FMV.X.W, the other funct3 code), `result` is the 10-bit one-hot class mask of operand a with the upper 22 bits zero, and `flags` is all zero. For a negative subnormal operand, only the negative-subnormal class bit (bit 2) is set.
Coverage gap: FCLASS.S classification (Test strategy item 19) has no witness. The suite only covers FSGNJ.S sign injection and the FMV.X.W / FMV.W.X raw copies; no test yet shows `result` as a one-hot class mask derived from operand a.
Prerequisites: Already witnessed by passing tests: combinational drive-and-settle with no clock; selection of the FMV/FCLASS group with operand a as the only used source (FMV.X.W raw copy case); zero flags for a non-flagging operation; unused-input junk discipline on b, int_in and rm.
New factor: Classification of operand a into a one-hot class mask (FCLASS.S) instead of a raw copy.
Stimulus: One combinational vector equivalent to a legal `fclass.s` instruction (for example `fclass.s a0, fa0`). Operand a is a negative subnormal: sign set, exponent field all zeros, non-zero fraction with several bits set, so it is neither the minimum nor the maximum subnormal pattern. The unused inputs b and int_in carry the standard distinguishable non-zero junk patterns, and rm carries a non-zero legal code. The rs2 field is zero, as in the legal instruction.
Support/witness path: None needed. The focal behavior is directly observable on the public `result` and `flags` ports after one simulator time step, with no clock and no prior state.
Public observations: Compare `result` in full: exactly the negative-subnormal class bit (bit 2) is set, exactly one bit is set within bits 9..0, and bits 31..10 are zero. `result` must differ from the raw operand a (not an FMV.X.W copy) and from the b and int_in junk. Compare `flags` in full: all five bits are zero, including bits 3..1.
Forbidden: Do not read or assert internal signals (r_sign, r_exp, r_sig, r_result, r_flags, u_round.*). Do not use a clock or reset. Do not use an unselected or reserved funct3 or funct7 encoding. Do not enumerate all ten classes or class-boundary pairs in this case. Do not vary rm, rs2_field or the unused inputs as an independence sweep. Do not re-assert the FMV.X.W, FMV.W.X or FSGNJ behaviors. Do not drive metavalues.

## Publica — incremento 4

Behavior: FLT.S with two ordinary (non-NaN, non-zero, normal) operands where val(a) < val(b) gives result bit 0 = 1, result bits 31..1 = 0, and flags all zero.
Coverage gap: Comparison group (funct7 0x50) has no witness. No current test produces a result that is an ordered predicate over the values of a and b: the four passing cases cover only sign injection, the two raw moves and classification.
Prerequisites: Already witnessed by passing cases: combinational drive-and-settle on all seven inputs; selection of a two-FP-operand operation by funct7 and funct3 with both a and b used (FSGNJ.S smoke); zero flags on a non-flagging operation; unused-input junk discipline on int_in and rm (FMV and FCLASS cases).
New factor: Ordered less-than comparison of two FP operand values producing a one-bit predicate result.
Stimulus: Select the legal instruction class flt.s (comparison group, less-than selector). Drive a with a positive normal value and b with a strictly greater positive normal value, the two being distinct bit patterns of ordinary magnitude (no NaN, no infinity, no zero, no subnormal). Drive int_in with the standard distinguishable junk pattern and rm with a non-zero legal code, since neither is used. Single combinational vector, no dependence on earlier state.
Support/witness path: None needed. The focal behavior is directly observable on the public result and flags ports after the inputs settle.
Public observations: The full 32-bit result equals the value one: bit 0 is set and bits 31..1 are all zero. The full 5-bit flags value is all zero, so NV and NX are clear and bits 3..1 are zero. Result is not equal to a, b or the int_in junk. Both outputs are fully resolved to 0/1.
Forbidden: Do not read or assert internal signals (r_sign, r_exp, r_sig, r_result, r_flags, u_round.*). Do not use a clock or reset. Do not use NaN, infinity, signed-zero or subnormal operands. Do not add a second operation, a swapped operand order, or a sweep of rm, funct3 or rs2_field to this case. Do not use unselected or reserved selector encodings. Do not check only one of the two outputs.


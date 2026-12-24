## Publica — incremento 1

Behavior: MV_X_W returns `a` on `result` bit for bit, without sign injection or NaN canonicalization.
Coverage gap: Raw move MV_X_W has no witness. The only passing case is one SGNJ vector that checks result alone, so no opcode yet shows an unmodified, bit-exact pass-through of `a`. Most other semantic classes are also still unwitnessed; this is the least complex of them.
Prerequisites: smoke_sgnj already witnesses combinational settling without a clock.; smoke_sgnj already witnesses that an fp_op value selects an operation and that `a` reaches `result`.
New factor: Selection of the raw FP-to-integer move
Stimulus: Select MV_X_W through fp_op. Give `a` a signaling NaN pattern with a distinctive nonzero payload. Give `b` and `x_src` values that differ clearly from `a` and from each other, with `b` carrying the opposite sign bit to `a`. Use a valid rounding mode. A wrong source, an injected sign or a canonicalized NaN would then be visible.
Support/witness path: No support sequence is needed. The unit is combinational, so one input vector followed by combinational settling exposes the behavior directly on the public outputs.
Public observations: `result` equals `a` in all bits, including the sign and NaN payload.; `flags` is zero.; `to_round` is deasserted.; `sign`, `exp`, `mant`, `special`, `special_result` and `special_flags` are all zero, with `exp` read as a signed integer.
Forbidden: Internal signals or hierarchy access.; Clock or reset.; Adding MV_W_X, other sign-injection opcodes, CLASS, comparisons, MIN/MAX or conversions to this case.; Walking-one sweeps, randomized vectors or an opcode sweep.; Removing or weakening the existing smoke_sgnj test.

## Publica — incremento 2

Behavior: MV_W_X copies x_src bit for bit to result.
Coverage gap: Raw moves (strategy section 6): MV_W_X has no witness that result is a bit-exact copy of the integer source x_src. The current suite witnesses only the MV_X_W half, which copies a. It also witnesses no operation that routes x_src to any output.
Prerequisites: A raw move passing its selected source unmodified to result, with zero flags and an inactive fp_round request (witnessed by the MV_X_W case).
New factor: Selection of x_src as the source of result.
Stimulus: Select MV_W_X with a valid rounding mode. Drive x_src with an asymmetric, sign-bit-set pattern that differs clearly from both floating-point operands. Drive a and b with distinct non-zero values, so that selecting the wrong source or injecting a sign would be visible.
Support/witness path: No support sequence is needed. The unit is combinational, so one input vector followed by combinational settling exposes the behavior directly on result.
Public observations: result equals x_src bit for bit.; flags is zero.; to_round is inactive.; sign, exp, mant, special, special_result and special_flags are all zero.
Forbidden: Using a clock, reset or any internal signal.; Repeating the MV_X_W or SGNJ relation with different values.; Adding other opcodes, unsupported codes, conversions or a walking-ones sweep to this case.

## Publica — incremento 3

Behavior: An fp_op in the unsupported low range (the codes this contract leaves to other FP units) produces zero on all nine outputs, including to_round, whatever values the data sources hold.
Coverage gap: Opcode selection, unsupported class: no witness yet shows that an fp_op outside the range served by this unit leaves every output at zero. The suite has only exercised supported codes (SGNJ, MV_X_W, MV_W_X).
Prerequisites: Opcode-driven selection of result is already witnessed by the passing SGNJ, MV_X_W and MV_W_X cases. No prior state, support transaction or untested transformation is required.
New factor: Unsupported fp_op selection
Stimulus: One combinational vector selecting an fp_op from the unsupported low range, with a, b and x_src all non-zero and mutually distinct and with a valid rm, so that any leaked source or derived value would be visible.
Support/witness path: None needed. Drive all five inputs, let the combinational logic settle without a clock, and read the outputs directly.
Public observations: result, flags, to_round, sign, exp (read as signed), mant, special, special_result and special_flags are all zero.
Forbidden: Do not sweep all opcodes or add the upper unsupported range as further vectors. Do not mix in any supported operation as a focal assertion. Do not use internal signals, a clock or reset. Do not treat this as coverage of the arithmetic operations themselves.

## Publica — incremento 4

Behavior: SGNJN combines the magnitude of a with the inverted sign bit of b.
Coverage gap: Sign injection with inversion (SGNJN) has no witness. The result sign must be the complement of the sign of b, with the magnitude taken from a. MIN/MAX, comparisons, CLASS, float-to-integer and integer-to-float also remain unwitnessed; SGNJN is selected as the least complex missing behavior.
Prerequisites: SGNJ witness: magnitude comes from a and sign is taken from b; MV_X_W witness: a reaches result bit for bit; Unsupported-code witness: fp_op gates the outputs
New factor: inversion of the injected sign
Stimulus: Select SGNJN with two positive, finite, nonzero operands of different magnitudes. Drive x_src with a distinct nonzero value and use a valid rounding mode. The expected result has the magnitude of a with a negative sign, which differs from what SGNJ, SGNJX or a raw move of a would give.
Support/witness path: No support sequence is needed. The unit is combinational, so a single public transaction drives all five inputs and observes the outputs after settling.
Public observations: result equals the magnitude of a with the sign bit set; flags are zero; to_round is inactive; sign, exp, mant, special, special_result and special_flags are all zero
Forbidden: Do not access internal signals or hierarchy; Do not use a clock or reset; Do not add SGNJX, NaN payload preservation or sign-combination sweeps to this case; Do not repeat the existing SGNJ causal relation with only different literals; Do not use unsupported or reserved fp_op codes or invalid rounding modes


## Publica — incremento 1

Behavior: Varying alu_op across all active operation encodings selects the corresponding arithmetic, shift, comparison, bitwise logic, or pass-through transformation of inputs a and b onto result.
Coverage gap: Operation decode and selection across active alu_op values beyond ADD
Prerequisites: Combinational propagation from ports a, b, and alu_op to result verified by the baseline ADD smoke test
New factor: Operation selection via alu_op
Stimulus: Hold a and b on two complementary asymmetric operand pairs whose active operation outcomes are mutually distinguishable across signed, unsigned, shift, bitwise, and pass-through semantics, while varying alu_op alone across every active operation selector.
Support/witness path: Direct combinational observation on port result when driving ports a, b, and alu_op; no sequential state or support sequence is required.
Public observations: Port result matches the distinct expected transformation for each active alu_op selector on the primary asymmetric operand pair.; Port result distinguishes unsigned comparison from zero outcomes on the complementary asymmetric operand pair.
Forbidden: Do not reference internal signals or internal decoder structure.; Do not target reserved or unallocated encodings as the coverage gap.; Do not drive clock edges or reset signals since alu is purely combinational.; Do not enumerate homogeneous operand combinations.

## Publica — incremento 2

Behavior: Modular 32-bit addition and subtraction wrap around modulo 2^32 without overflow traps across unsigned carry/borrow boundaries and signed positive-to-negative extrema
Coverage gap: 32-bit modular arithmetic wrap-around and signed/unsigned boundary crossings for ADD and SUB (Test Strategy section 2)
Prerequisites: Combinational ADD execution with odd unmasked least-significant bit (verified by test_alu_smoke); Distinct alu_op decoding for ADD and SUB against all other active operations (verified by test_alu_active_op_selection)
New factor: 32-bit modular wrap-around across arithmetic extrema
Stimulus: Hold one operand at the maximum signed positive value while varying the second operand across zero, unit value, and all-ones under ADD and SUB; then hold the first operand at zero while varying the second operand across unit value, minimum signed negative value, and all-ones under ADD and SUB.
Support/witness path: Direct public-port observation: alu is purely combinational, so applying operand pairs and the ADD or SUB operation code directly on the input ports immediately exposes the wrapped 32-bit result on the output port with no sequential support sequence required.
Public observations: result port matches the 32-bit unsigned sum modulo 2^32 on ADD across zero, signed-overflow, and unsigned-carry boundaries; result port matches the 32-bit unsigned difference modulo 2^32 on SUB across zero, signed-underflow, and unsigned-borrow boundaries
Forbidden: Inspecting or driving internal DUT signals instead of public ports a, b, alu_op, and result; Repeating non-wrapping nominal ADD or SUB operand pairs without boundary crossings; Assuming clock, reset, or sequential latency on the purely combinational alu entity; Enumerating redundant arbitrary operand pairs outside the boundary crossings

## Publica — incremento 3

Behavior: For shift operations SLL, SRL, and SRA, a shift amount of zero leaves operand a unmodified on result, while a shift amount of thirty-one displaces the extreme bit across the full 32-bit width with zero fill for SLL and SRL and sign-bit replication for SRA.
Coverage gap: Shift amount boundaries (minimum zero shift and maximum thirty-one-bit shift) for SLL, SRL, and SRA
Prerequisites: test_alu_active_op_selection confirms combinational decode and execution of SLL, SRL, and SRA
New factor: Extreme 5-bit shift amount boundary counts
Stimulus: Drive SLL, SRL, and SRA on distinguishable operands covering both non-negative and negative sign bits while varying the shift amount to its minimum zero count and maximum thirty-one-bit count with upper bits of operand b held at zero.
Support/witness path: Direct combinational observation on declared ports a, b, alu_op, and result without any support sequence.
Public observations: result equals operand a unmodified on SLL, SRL, and SRA when the five-bit shift amount is zero.; result places the least-significant bit of a at the most-significant position with zero-filled lower bits on SLL when the shift amount is thirty-one.; result places the sign bit of a at the least-significant position with zero-filled upper bits on SRL when the shift amount is thirty-one.; result replicates the sign bit of a across all thirty-two bits on SRA for both sign-bit polarities when the shift amount is thirty-one.
Forbidden: Do not inspect internal signals or architecture state outside declared entity ports.; Do not drive reserved alu_op encodings.; Do not repeat intermediate shift amounts already exercised in active operation selection.

## Publica — incremento 4

Behavior: SLT and SLTU evaluate strict less-than (a < b), outputting zero whenever a equals b across zero, sign-bit threshold, and all-ones values while flipping outcomes around the maximum-positive versus minimum-negative boundary according to signed versus unsigned interpretation.
Coverage gap: Comparison Boundaries (SLT and SLTU strict inequality for equal operands and sign-bit boundary adjacency)
Prerequisites: test_alu_active_op_selection (SLT and SLTU decoding and basic signed versus unsigned divergence)
New factor: strict less-than comparison behavior at equal-operand and sign-bit boundary adjacency
Stimulus: Combinational operand pairs stepping across the maximum-positive to minimum-negative sign-bit threshold with one operand held at the sign-bit boundary, together with equal-operand pairs at zero, the sign-bit boundary, and all-ones under both signed and unsigned comparison modes.
Support/witness path: Direct combinational driving of public inputs a, b, and alu_op with direct observation of public output result; no sequential or multi-instruction support path is required.
Public observations: result is zero for all equal-operand pairs under both signed and unsigned comparison operations; result reflects opposite outcomes between signed and unsigned comparisons when operands lie adjacent across the maximum-positive to minimum-negative boundary
Forbidden: Do not target reserved alu_op encodings; Do not test non-comparison operations or arithmetic wrap-around in this case; Do not repeat only generic positive-versus-negative pairs without equal-operand and boundary-adjacent cases


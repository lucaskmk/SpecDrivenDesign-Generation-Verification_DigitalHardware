## Publica — incremento 1

Behavior: All five immediate outputs depend only on their designated immediate source bit positions. When those source positions are unchanged and only opcode/non-immediate bits vary, imm_i, imm_s, imm_b, imm_u, and imm_j must remain identical.
Coverage gap: Opcode independence: the declared behavior that no opcode or other non-immediate instruction bit alters any immediate output, while the I/S/B/U/J source bit positions are held fixed, currently has no public-port witness.
Prerequisites: Concurrent correct mapping of all five immediates for a baseline instruction word, already witnessed by the passing smoke test (all five outputs checked against the reference bit equations for a non-palindromic vector with instr(31)=1).
New factor: opcode independence
Stimulus: Drive two legal RV32I instruction stimuli whose entire bit range above the opcode field is identical and whose opcode fields differ, so every I/S/B/U/J immediate source position is preserved while only opcode/non-immediate bits change. Use an operand-zero arithmetic pair so both stimuli are legal assembled instructions; do not introduce any reserved, illegal, or unallocated encoding.
Support/witness path: Support only: apply the already-witnessed baseline instruction as the first stimulus and the opcode-differing variant as the second stimulus through the public instr port. No prior state, clock, reset, or internal observation is involved; the baseline mapping correctness is inherited from the existing passing witness and is not re-counted as new coverage.
Public observations: imm_i, imm_s, imm_b, imm_u, and imm_j are equal between the two opcode-varying stimuli, demonstrating that changing only opcode/non-immediate bits leaves all five immediates unchanged.
Forbidden: Do not inspect internal signals or hierarchy; do not require clk/rst; do not enumerate all opcodes, funct3 values, or operand combinations; do not re-assert the baseline mapping as newly covered; do not select illegal, reserved, or malformed encodings; do not treat the fixed-zero-bit or sign-extension facts already witnessed by the smoke test as new evidence.

## Publica — incremento 2

Behavior: When instr(31) = 0, the sign-extension regions of imm_i, imm_s, imm_b and imm_j are filled with zeros while the mapped source bits and the fixed-zero bits (imm_b(0), imm_j(0), imm_u(11:0)) keep their prescribed values.
Coverage gap: The declared edge case 'instr(31) = 0 gives zero-filled sign-extension regions' has no public-port witness. The passing suite only exercises instr(31) = 1 (one-filled sign extension) in the smoke vector; the complementary zero-fill polarity of every sign-extension region is unobserved.
Prerequisites: Smoke test: establishes the independent reference calculation from the contract bit equations and demonstrates that all five outputs are observable through the declared ports for a sign-bit-set vector.; Opcode-independence test: establishes that non-immediate instruction bits do not alter any output, so a single-vector comparison isolates the immediate source fields.
New factor: Sign-extension fill polarity (instr(31) = 0)
Stimulus: One legal RV32I instruction assembled with assemble_rv32i whose bit 31 is 0, selected so the immediate source fields carry distinct non-palindromic values; drive instr and allow combinational propagation to settle before observing.
Support/witness path: None required. The focal behavior is directly observable through the public output ports; the single instr drive plus observation of the five immediates is the witness transaction itself. The existing smoke vector is counted only as the reference-calculation prerequisite, not as new coverage.
Public observations: Compare all five outputs against the independent reference calculation: imm_i(31 downto 12), imm_s(31 downto 12), imm_b(31 downto 13) and imm_j(31 downto 21) must be zero-filled; imm_b(0) and imm_j(0) must remain 0; imm_u(11 downto 0) must remain 0; the mapped source-bit regions must match their prescribed positions.
Forbidden: Do not inspect internal signals or hierarchy; do not enumerate every source bit or produce a Cartesian product of operands; do not count the existing sign-bit-set smoke vector as covering the zero-fill edge; do not select reserved, illegal or malformed encodings; do not introduce clock, reset or stateful sequences.


## Publica — incremento 1

Behavior: For the all-zero instruction word, all five immediate outputs are zero.
Coverage gap: Zero instruction word baseline: the current suite only checks imm_i for an all-ones instruction; it has no witness for the all-zero instruction word across all five immediate outputs.
Prerequisites: None; the component is purely combinational and the existing suite already demonstrates that driving instr and waiting for combinational propagation is a valid public-port witness path.
New factor: All-zero instruction word produces zero on all five immediate outputs.
Stimulus: Drive the all-zero instruction word on instr and observe all five immediate outputs after combinational propagation.
Support/witness path: No support sequence is required; the focal behavior is directly observable on the public outputs.
Public observations: imm_i, imm_s, imm_b, imm_u, and imm_j all equal zero.
Forbidden: Do not use internal signals or hierarchy; do not assume an opcode; do not check only imm_i; do not set any instruction bit to one.

## Publica — incremento 2

Behavior: imm_u equals instr(31 downto 12) placed at bits 31..12 with bits 11..0 zero
Coverage gap: imm_u nonzero routing and zero fill
Prerequisites: none beyond the existing zero-instruction baseline
New factor: nonzero U immediate routing and zero fill
Stimulus: drive a single instruction word with distinct patterns in instr(31 downto 12) and nonzero bits in instr(11 downto 0), then observe imm_u
Support/witness path: none (combinational, direct public port)
Public observations: imm_u
Forbidden: do not assert other outputs; do not use internal signals; do not use illegal encodings

## Publica — incremento 3

Behavior: imm_s is the sign-extended concatenation instr(31 downto 25) || instr(11 downto 7); the low five immediate bits come from instr(11 downto 7), the upper seven from instr(31 downto 25), and the assembled bit 11 is copied into imm_s(31 downto 12)
Coverage gap: S immediate extraction and sign extension: the current suite has no public-port witness for imm_s
Prerequisites: None; the component is purely combinational and the already-passing all-zero baseline confirms imm_s is observable through the public port
New factor: S immediate extraction and sign extension
Stimulus: Drive instr with distinct, non-identical patterns in the two S source fields (instr(31 downto 25) and instr(11 downto 7)), including one assembled 12-bit immediate whose bit 11 is set so that sign extension is exercised, and observe imm_s
Support/witness path: None required; imm_s is a declared output observable after combinational propagation
Public observations: imm_s
Forbidden: Do not read internal signals or hierarchy; do not require opcode validity; do not enumerate all field values; do not re-test imm_i, imm_u, or the all-zero baseline

## Publica — incremento 4

Behavior: imm_b is the sign-extended concatenation instr(31) || instr(7) || instr(30 downto 25) || instr(11 downto 8) || '0'; its least-significant bit is always zero and its sign bit is the assembled bit 12, which is copied into every more-significant output bit.
Coverage gap: B immediate routing and sign extension: no test drives the B-type source fields (instr(31), instr(7), instr(30 downto 25), instr(11 downto 8)) and observes imm_b, so the imm_b output has no public-port witness at all. The I immediate is already witnessed for sign extension (instr = 0xFFFFFFFF), the S immediate is fully witnessed, and the U immediate is fully witnessed, so the least complex still-unwitnessed behavior is the B immediate.
Prerequisites: The already-passing zero-instruction test supplies the baseline witness (instr = 0 yields imm_b = 0). The component is purely combinational, so no state, sequence, or reset is required; only the public instr input port and the public imm_b output port are used.
New factor: imm_b extraction from the scattered B-type source fields
Stimulus: Drive the public instr port with words whose four B-type source groups (instr(31), instr(7), instr(30 downto 25), instr(11 downto 8)) carry distinct, non-identical patterns, and include assembled 13-bit B-immediate values on both sides of the sign boundary (just below and at the point where the assembled bit 12 becomes one), then observe imm_b after combinational settling.
Support/witness path: No support sequence is needed: the focal behavior is directly observable on the public imm_b port. The already-passing zero-instruction test provides the baseline imm_b = 0 witness; the new case drives the B source fields on the public instr port and reads imm_b after a short combinational propagation delay.
Public observations: The value of imm_b for each driven instr word, including the fixed zero least-significant bit and the sign-extended high bits above the assembled bit 12.
Forbidden: Do not read internal signals or hierarchy; do not let non-source instruction bits (instr(24 downto 12) and instr(6 downto 0)) alter imm_b; do not require any particular opcode or instruction validity; do not enumerate every field value.


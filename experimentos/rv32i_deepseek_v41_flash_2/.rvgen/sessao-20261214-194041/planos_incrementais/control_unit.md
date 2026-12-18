## Publica — incremento 1

Behavior: Decode an AUIPC instruction to the AUIPC control vector: reg_write=1, mem_write=0, alu_src_a_pc=1, alu_src_b_imm=1, alu_op=0000, wb_sel=00, imm_sel=011, is_jal=0, is_jalr=0, is_branch=0, is_load=0, is_store=0, illegal=0.
Coverage gap: AUIPC opcode class decode (opcode 0x17) has no public-port witness; only LUI (opcode 0x37) is covered.
Prerequisites: The existing LUI decode test passes and establishes combinational full-vector observation through the public ports.
New factor: AUIPC opcode class decode
Stimulus: Apply a single legal AUIPC instruction with canonical rd, rs1, rs2 fields and U-type immediate bits; hold instr constant and observe all 13 outputs.
Support/witness path: Reuse the existing LUI decode test's public-port observation pattern: drive instr, allow combinational propagation, and read all 13 outputs.
Public observations: reg_write=1, mem_write=0, alu_src_a_pc=1, alu_src_b_imm=1, alu_op=0000, wb_sel=00, imm_sel=011, is_jal=0, is_jalr=0, is_branch=0, is_load=0, is_store=0, illegal=0.
Forbidden: Do not access internal signals; do not toggle clock; do not combine with other opcode classes; do not use illegal or reserved encodings; do not test immediate contents as a new factor.

## Publica — incremento 2

Behavior: Decode of a legal JAL instruction yields the JAL control vector: reg_write=1, mem_write=0, alu_src_a_pc=1, alu_src_b_imm=1, alu_op=0000, wb_sel=10, imm_sel=100, is_jal=1, is_jalr=0, is_branch=0, is_load=0, is_store=0, illegal=0.
Coverage gap: JAL opcode class (0x6F) decode vector is not witnessed; only LUI (0x37) and AUIPC (0x17) U-type classes are covered.
Prerequisites: Combinational observation of the 13 public outputs after driving instr, as already exercised by the LUI and AUIPC witnesses.
New factor: JAL opcode class decode
Stimulus: Apply a legal JAL instruction with canonical register fields and a J-type immediate; observe the 13 public control outputs after combinational propagation.
Support/witness path: The existing LUI and AUIPC witnesses already establish the combinational drive-and-observe procedure; no additional support sequence is required because the focal behavior is directly observable on the public outputs.
Public observations: reg_write, mem_write, alu_src_a_pc, alu_src_b_imm, alu_op, wb_sel, imm_sel, is_jal, is_jalr, is_branch, is_load, is_store, illegal
Forbidden: Do not use internal signals; do not toggle a clock; do not test illegal JAL encodings; do not enumerate other opcode classes.

## Publica — incremento 3

Behavior: Decoding one legal JALR instruction produces the JALR control vector on the 13 public outputs.
Coverage gap: JALR opcode class (0x67): no public-port witness yet for the JALR control vector.
Prerequisites: The suite already witnesses the LUI, AUIPC and JAL opcode classes with full 13-output vectors, so driving instr and reading the 13 outputs is an established public witness path.
New factor: JALR opcode-class decode.
Stimulus: Present a single legal JALR instruction word (assembled from a legal source line with a canonical destination register and a non-zero I-type immediate) on instr and read the 13 control outputs after one combinational delay.
Support/witness path: Drive instr with the assembled JALR word, wait one combinational delay, then read the 13 outputs; no clock edge is used.
Public observations: reg_write=1, mem_write=0, alu_src_a_pc=0, alu_src_b_imm=1, alu_op=0000, wb_sel=10, imm_sel=000, is_jal=0, is_jalr=1, is_branch=0, is_load=0, is_store=0, illegal=0.
Forbidden: Do not read internal signals or hierarchy; do not use reserved, illegal or malformed encodings; do not toggle a clock; do not assert on fields outside the JALR vector; do not combine JALR with another opcode class in the same case.


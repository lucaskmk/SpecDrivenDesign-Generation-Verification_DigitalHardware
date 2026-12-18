## Publica — incremento 1

Behavior: For a legal AUIPC instruction, control asserts alu_a_src='1' so the consumer supplies the current PC as ALU operand A.
Coverage gap: AUIPC opcode-class decode has no public-port witness; specifically the PC-to-ALU-A route (alu_a_src='1') is unobserved. Already witnessed only: LUI reg_write='1'.
Prerequisites: Passing witness: LUI (opcode 0110111) sets reg_write='1'. control is purely combinational with no clock, reset, or state, so there is no stateful prerequisite; the related prior evidence is only the U-type opcode decode.
New factor: AUIPC PC-source selection (alu_a_src='1')
Stimulus: Drive one legal `auipc` instruction with a distinguishable non-zero rd and a U immediate with many upper bits set; let instr settle and sample the public outputs combinationally.
Support/witness path: None; a single combinational read of the declared ports after instr settles is sufficient. No clock edge, reset, internal signal, ROM/RAM, or support transaction is needed.
Public observations: alu_a_src == '1' for the AUIPC stimulus
Forbidden: Do not select reserved, illegal, unallocated, or malformed encodings (including all-zero, all-ones, FENCE, ECALL/EBREAK/CSR, RV32M, bad funct3/funct7, or illegal shift patterns) as the gap; do not inspect or require internals; do not require x0 write suppression; do not make new_factor a compound of multiple behaviors; do not put binary/hex instruction encodings, Python, Cocotb code, clock edges, or test steps in stimulus.

## Publica — incremento 2

Behavior: A legal RV32I store instruction drives the memory-write control output mem_write to '1'
Coverage gap: STORE opcode class: no public-port witness that a legal store instruction asserts mem_write='1'
Prerequisites: Ability to drive the single input port instr with a legal RV32I instruction word, already witnessed by the passing LUI and AUIPC cases; Ability to observe combinational outputs after instr settles, already witnessed by the passing LUI and AUIPC cases
New factor: mem_write assertion for the STORE class
Stimulus: Drive a legal RV32I store-word instruction with register base and register source operands; no other stimulus class
Support/witness path: Direct public-port observation of mem_write after driving instr; no support sequence needed
Public observations: mem_write == '1'
Forbidden: Do not assert any output other than mem_write; Do not use reserved, illegal, unallocated, or malformed instruction encodings; Do not require internal signals or implementation details; Do not include binary encodings, instruction words, hex literals, Python, Cocotb code, clock edges, or test steps in the stimulus

## Publica — incremento 3

Behavior: A legal LOAD instruction asserts load_en.
Coverage gap: LOAD opcode class has no public-port witness for load_en; the memory-access class currently has only the STORE mem_write witness.
Prerequisites: Combinational drive of instr and sampling of declared outputs is already witnessed by the passing LUI, AUIPC, and SW cases.; Memory-access opcode decode has a passing public witness: STORE asserts mem_write.
New factor: load_en assertion for LOAD, the read direction of the already-witnessed memory-access class
Stimulus: Drive instr with the word produced by assemble_rv32i for a legal word-load scenario such as lw x5, 0(x6).
Support/witness path: none; instr is the only input and load_en is a declared output, so the witness is direct combinational observation with no support sequence
Public observations: load_en == 1
Forbidden: Do not inspect internal signals or require implementation internals.; Do not use reserved, illegal, or malformed encodings as the stimulus.; Do not assert the full output vector or other opcode classes in this case.; Do not use binary or hexadecimal instruction literals in the stimulus.; Do not treat rd = x0 as changing control outputs.

## Publica — incremento 4

Behavior: A valid B-type branch instruction marks the branch control output
Coverage gap: BRANCH opcode class: no public-port witness that a legal B-type branch asserts branch = '1'
Prerequisites: Already witnessed by passing public-port cases that control is a combinational decode of instr: LUI reg_write, AUIPC alu_a_src, STORE mem_write, and LOAD load_en; no state, memory transaction, or prior control-flow witness is required
New factor: branch indicator assertion for a legal B-type branch
Stimulus: Drive instr with a legal RV32I B-type branch assembled from source with a resolvable branch target, then observe the combinational outputs
Support/witness path: none; direct public-port combinational observation of branch after instr settles
Public observations: branch = 1 for a legal B-type branch instruction
Forbidden: reserved, illegal, unallocated, or malformed instruction encodings, including reserved BRANCH funct3 values; implementation internals or non-declared signals; exhaustive enumeration of branch conditions or all opcodes; asserting jump, jalr, reg_write, mem_write, load_en, or any compound behavior as the focal evidence; binary encodings, instruction-word literals, hex literals, Python, Cocotb steps, or clock-edge sequences in the stimulus


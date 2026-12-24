## Publica — incremento 1

Behavior: The raw field outputs rs1_addr, rs2_addr, rd_addr and funct3 each copy their own fixed instruction field.
Coverage gap: Test strategy section 3 (register address and funct3 slicing) has no witness. The current suite observes only imm, for a single OP-IMM instruction with an all-ones I immediate.
Prerequisites: Driving instr and observing a settled combinational output through public ports, already witnessed by smoke_addi_immediate.
New factor: Raw instruction field extraction
Stimulus: A legal register-register (OP class) instruction whose destination and two source registers are all distinct and non-zero, with a non-zero funct3. Choose registers so that swapping or shifting any field would give a visibly different result.
Support/witness path: No support sequence is needed. Drive the single instruction on instr, allow combinational settling, and read the four raw field ports directly.
Public observations: rs1_addr equals the first source register named in the assembly; rs2_addr equals the second source register named in the assembly; rd_addr equals the destination register named in the assembly; funct3 equals the function code of the selected operation
Forbidden: Internal or hierarchical signal access; Clock or reset; Reserved, illegal or malformed instruction encodings; Exhaustive sweeps of register numbers or funct3 values; Counting control, alu_op or immediate decode as newly covered by this case

## Publica — incremento 1

Behavior: Each raw field output (rs1_addr, rs2_addr, rd_addr, funct3) reflects its own fixed field of the current instruction.
Coverage gap: Register address and funct3 slicing (strategy section 3): no existing test observes rs1_addr, rs2_addr, rd_addr or funct3, so there is no public-port witness that each raw output copies its own bit range.
Prerequisites: Combinational drive and settle of instr with observation of a public output, already witnessed by the passing ADDI immediate smoke test.
New factor: Fixed-position raw field extraction
Stimulus: A single legal register-register instruction whose destination and two source registers are all different non-zero registers, chosen so that a swapped or misaligned field is distinguishable, with a funct3 value that is not zero.
Support/witness path: No support sequence is needed. The focal behavior is directly observable on the raw field output ports after combinational settling.
Public observations: rs1_addr and rs2_addr equal the source register indices written in the assembly, rd_addr equals the destination register index, and funct3 equals the value defined for the chosen operation. Failure messages report instr and the output name.
Forbidden: Internal signals or hierarchy access; clock or reset; reserved, illegal or malformed encodings; exhaustive register or funct3 sweeps; asserting alu_op, operand selectors, write-back selector, immediate or control flags as newly covered behavior.

## Publica — incremento 2

Behavior: The STORE opcode selects the store control flags: mem_write and is_mem are active, while reg_write, is_branch, is_jal and is_jalr are inactive.
Coverage gap: No existing test observes any control output, so the opcode-driven control decode has no public witness. The simplest open class is STORE: it asserts the memory write and memory access flags and suppresses the register write.
Prerequisites: Passing witnesses already show that public outputs settle combinationally from the current instr (I-immediate smoke test) and that instruction fields are sliced correctly (raw field test).
New factor: Opcode-driven store control decode
Stimulus: One legal word-store instruction with distinct non-zero base and source registers and a small non-negative offset.
Support/witness path: No support sequence is needed. The decoder is combinational, so the control flags are directly observable after settling on the single store instruction.
Public observations: mem_write and is_mem are active; reg_write, is_branch, is_jal and is_jalr are inactive.
Forbidden: Do not assert the S-format immediate, ALU operation, operand selectors, write-back selector or raw fields. Do not sweep opcodes, funct3 values or operands. Do not use a clock, reset, internal signals or reserved or illegal encodings.

## Publica — incremento 2

Behavior: A store-class opcode selects the store control flags.
Coverage gap: No existing test witnesses any control output selected by the opcode. The smoke case checks only the immediate, and the approved case checks only the raw field outputs. The STORE control row (memory write and memory access asserted, register write inactive) has no public-port evidence.
Prerequisites: Driving the instruction input and observing decoder outputs after combinational settling, already witnessed by the passing immediate and raw field cases.
New factor: Opcode-selected store control decode
Stimulus: A single legal aligned word-store instruction, applied directly to the instruction input. No earlier instruction or other support sequence is needed.
Support/witness path: No support transaction is required. The control flags are directly observable on public ports after the store instruction settles.
Public observations: mem_write is asserted, is_mem is asserted, reg_write is inactive, and is_branch, is_jal and is_jalr are inactive.
Forbidden: Do not assert the immediate, raw register fields, funct3, alu_op, operand selectors or write-back selector. Do not add load, branch, jump or unknown-opcode stimuli. Do not sweep opcodes or operand values. Do not use a clock, reset, internal signals, or reserved or malformed encodings.

## Publica — incremento 3

Behavior: For an OP-class instruction, `alu_op` bit 3 follows `instr(30)`, so the alternate register-register operation is encoded distinctly from its base operation.
Coverage gap: `alu_op` decode for the OP class where `instr(30)` selects the alternate operation (strategy section 5 and the SUB anchor vector). No current test observes `alu_op`.
Prerequisites: Raw `funct3` and register field slicing, witnessed by the raw field outputs test; Combinational drive-and-settle observation of public outputs, witnessed by the smoke test
New factor: Contribution of `instr(30)` to `alu_op` in the OP class
Stimulus: A single legal register-register subtraction with distinct non-zero register operands and destination.
Support/witness path: No support sequence is needed. The focal behavior is directly observable on `alu_op` after combinational settling.
Public observations: `alu_op` carries the SUB encoding defined in the contract's `alu_op` table
Forbidden: Internal signals or hierarchy access; Clock or reset; Reserved, illegal or malformed instruction encodings; Sweeping multiple operations or operand values; Re-asserting raw field slicing or STORE control flags as new coverage; Adding OP-IMM masking, immediate format or operand selector behavior to this case

## Publica — incremento 4

Behavior: For an OP-IMM instruction whose funct3 is not the right-shift group, instr(30) does not drive alu_op bit 3, so an add-immediate stays ADD and never becomes SUB.
Coverage gap: ADDI with instr(30) set has no alu_op witness. The smoke case drives such a word but asserts only imm, so nothing shows that OP-IMM outside funct3 101 forces alu_op bit 3 to zero.
Prerequisites: The OP-class SUB case already witnesses that instr(30) can drive alu_op bit 3.; The ADDI smoke case already witnesses that a negative add-immediate is decoded with its sign-extended I immediate through public ports.
New factor: OP-IMM suppression of instr(30) in alu_op
Stimulus: A single legal add-immediate instruction with a negative immediate whose encoding has instruction bit thirty set, using non-zero destination and source registers.
Support/witness path: No support sequence is needed. The decoder is combinational, and the focal behavior is directly observable on alu_op after settling.
Public observations: alu_op reports the ADD operation, not SUB.
Forbidden: Internal signals or hierarchy access; Clock or reset; Reserved, illegal or malformed instruction encodings; Sweeping funct3, immediates or register addresses; Re-asserting immediate extension, raw field slicing or store control flags as new coverage; Adding shift-immediate or other OP-IMM operations to this case


## Publica — incremento 1

Behavior: XOR: result = a XOR b (bitwise exclusive OR) for the selector triple (opcode 0x33, funct3 100, funct7 0000000).
Coverage gap: TS-8 OP base funct3 routing: the XOR operation under opcode 0x33, funct7 0000000, funct3 100 is not yet witnessed. The current suite covers only ADD (funct3 000) within this opcode/funct7 group.
Prerequisites: ADD under opcode 0x33, funct7 0000000, funct3 000 is already witnessed by the current passing suite.
New factor: funct3 selection within the OP base group (opcode 0x33, funct7 0000000): from funct3 000 (ADD) to funct3 100 (XOR).
Stimulus: Drive the ALU with opcode 0x33, funct7 0000000, funct3 100. Choose operands a and b that are pairwise distinguishable so that the XOR result differs from the results of all other defined operations under the same opcode and funct7 (ADD, SLL, SLT, SLTU, SRL, OR, AND). The operands should be selected such that no two operations in this group produce the same result for the given inputs, ensuring a wrong funct3 selection cannot pass.
Support/witness path: None required. The ALU is fully combinational; the stimulus directly exercises the XOR operation through the public ports and observes the result.
Public observations: The result output equals the bitwise XOR of a and b for the driven operands. This is observable solely through the public result port.
Forbidden: Do not use reserved or illegal encodings. Do not require internal signals. Do not enumerate all funct3 values in a single case; each case must have exactly one focal behavior. Do not repeat the causal relation of ADD with different literals.

## Publica — incremento 2

Behavior: funct7 0x20 selects the SUB/XNOR/SRA/ORN/ANDN group under opcode 0x33. Each funct3 value within this group produces a result distinct from the funct7 0x0000000 group and from the other funct3 values in the same group.
Coverage gap: The second funct7 group under opcode 0x33 (funct7 0x20) has no public-port witness. The accumulated suite only covers funct7 0x0000000 (ADD, XOR). The operations SUB, XNOR, SRA, ORN, ANDN defined under funct7 0x20 are not witnessed.
Prerequisites: opcode 0x33 base path (funct7 0x0000000) is witnessed by ADD and XOR. No other prerequisites are needed.
New factor: funct7 value 0x20 under opcode 0x33
Stimulus: Drive the ALU with opcode 0x33 and funct7 0x20. Vary funct3 over the five defined values for this group (000, 100, 101, 110, 111). Choose operands a and b such that the five operations produce pairwise-distinct 32-bit results.
Support/witness path: None. The case is directly observable through public ports.
Public observations: result output for each funct3 value under opcode 0x33 and funct7 0x20.
Forbidden: Do not require internal signals. Do not test reserved or illegal encodings. Do not use hex literals in the stimulus description.

## Publica — incremento 3

Behavior: LUI drives result directly from the b input, ignoring a, pc, funct3, and funct7.
Coverage gap: LUI opcode class pass-through has no public-port witness.
Prerequisites: Public input ports are drivable and result is combinational; no architectural state or prior witness is required.
New factor: LUI opcode class pass-through
Stimulus: Apply the LUI opcode class with a non-zero b operand and arbitrary a, pc, funct3, and funct7; observe that result follows b.
Support/witness path: None; the focal behavior is directly observable on the public result port.
Public observations: The public result port equals the b input for the LUI opcode class and is independent of a, pc, funct3, and funct7.
Forbidden: Do not observe internal signals; do not use reserved or illegal encodings; do not claim AUIPC or OP-IMM coverage from this case.

## Publica — incremento 4

Behavior: AUIPC drives result as the 32-bit sum of pc and the U immediate on b, reduced modulo 2^32.
Coverage gap: AUIPC opcode class has no public-port witness; the accumulated suite only witnesses LUI pass-through and OP arithmetic/logic.
Prerequisites: Existing LUI pass-through witness establishes that the U immediate on b is consumed by the U-type opcode class; existing ADD witness establishes 32-bit addition.
New factor: AUIPC
Stimulus: Drive the AUIPC opcode class with a non-zero pc and a non-zero U immediate on b, choosing values whose sum is distinguishable from b and from a; leave a and the selector fields at values that would be observable if consumed.
Support/witness path: Support only: the already passing LUI pass-through case and the already passing ADD case. The new public witness transaction is the single AUIPC opcode-class observation on the result port.
Public observations: The result port equals the 32-bit sum of pc and b for the AUIPC selector; the result is not merely b and not merely a.
Forbidden: Do not require internal alu_m or m_result; do not use reserved, illegal, unallocated, or malformed encodings; do not count the LUI or ADD support witnesses as new coverage; do not introduce more than one new semantic factor.


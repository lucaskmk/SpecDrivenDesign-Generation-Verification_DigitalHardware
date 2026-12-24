## Publica — incremento 1

Behavior: For ADDI, the instruction bit that selects SUB in the OP class belongs to the immediate, so alu_op must remain ADD.
Coverage gap: T5 / ADDI edge case: no witness shows that OP-IMM with funct3 of ADDI and funct7(5) set keeps alu_op at ADD. The current suite only witnesses OP SUB selecting alu_op SUB.
Prerequisites: OP with the SUB function fields selects alu_op SUB (witnessed by smoke_op_sub_selects_alu_op)
New factor: Opcode class OP-IMM suppresses funct7(5) in alu_op when funct3 selects ADDI
Stimulus: Present a legal ADDI instruction whose immediate has the bit corresponding to funct7(5) set, with the same funct3 and funct7 fields as the existing SUB witness, so that only the opcode class differs from that test.
Support/witness path: None required: the focal behavior is directly observable on the public output alu_op after combinational settling.
Public observations: alu_op equals the ADD operation code, not the SUB operation code
Forbidden: Accessing internal signals or hierarchy; Assuming clk, rst or any other undeclared port; Using reserved, illegal, unallocated or malformed instruction encodings; Repeating the OP SUB case as a new case or claiming it as new coverage; Sweeping funct3, funct7 or immediate values; Adding shift-immediate, memory-width, write-back or control-transfer checks to this case

## Publica — incremento 2

Behavior: For an OP-IMM arithmetic right shift, alu_op selects SRA rather than SRL.
Coverage gap: T4 / OP-IMM edge case: the right-shift function is the only OP-IMM operation where funct7(5) reaches the top bit of alu_op. The suite only witnesses OP selecting SUB and ADDI ignoring that bit. A decoder that always clears the top bit of alu_op for OP-IMM would pass both tests and still execute SRAI as SRLI.
Prerequisites: OP with funct7(5) set propagates that bit to the top bit of alu_op (witnessed by smoke_op_sub_selects_alu_op).; OP-IMM ADDI with funct7(5) set keeps alu_op at ADD (witnessed by addi_immediate_bit_does_not_select_sub).
New factor: The right-shift funct3 enables funct7(5) to select the operation within OP-IMM.
Stimulus: Present the decoded opcode, funct3 and funct7 fields of one legal SRAI instruction with a nonzero in-range shift amount. Relative to the accumulated ADDI case, the opcode class and the set funct7(5) are unchanged, and the semantic change is the right-shift function.
Support/witness path: None required: the entity is purely combinational and alu_op is a public output, so the focal behavior is directly observable after a short nonzero settling time.
Public observations: alu_op equals the contract's SRA operation code, distinct from the SRL and ADD codes.
Forbidden: Accessing internal signals or any port not declared by control_unit.; Using a clock or reset, since the entity declares neither.; Using reserved, illegal, unallocated or malformed instruction encodings.; Repeating the SUB or ADDI cases, or sweeping other funct3, funct7 or shift-amount values.; Claiming coverage of other instruction classes, memory width, write-back selection or control-transfer flags in this case.

## Publica — incremento 3

Behavior: When the opcode identifies a STORE, the decoder asserts mem_write.
Coverage gap: T1, STORE class row: no test observes any output other than alu_op, and no memory-class opcode has been applied. There is no public-port witness that a store enables the data-memory write.
Prerequisites: Combinational decoding of opcode, funct3 and funct7 after a nonzero settle time is witnessed by the passing OP SUB smoke test.; Opcode-dependent decoding is witnessed by the passing OP SUB and ADDI tests, which give different alu_op values for the same funct3 and funct7 fields.
New factor: STORE opcode class asserting mem_write
Stimulus: Present the decoded fields of one legal word store (sw) with a small non-negative aligned offset, so that the upper immediate bits seen on funct7 are all zero. Use the word form so that the access width equals the default and does not become a second new factor.
Support/witness path: None required: mem_write is a direct public output of this combinational entity. No prior state, preceding instruction or support transaction is needed.
Public observations: mem_write is asserted for the word store.
Forbidden: Do not access internal signals, processes or hierarchy of the entity.; Do not introduce a clock, a reset or any port not declared by control_unit.; Do not use reserved, illegal, unallocated or malformed instruction encodings, or non-binary input values.; Do not use byte or halfword stores, or claim coverage of data_width slicing from funct3.; Do not sweep opcodes, funct3 values, funct7 values, offsets or register operands.; Do not repeat the alu_op selection relations already witnessed for SUB, ADDI and SRAI.; Do not combine this case with loads, branches, jumps, LUI or AUIPC.

## Publica — incremento 4

Behavior: For a STORE instruction with halfword size, data_width reports halfword instead of the default word width.
Coverage gap: T7 memory width slicing: no existing test observes data_width. The passing store test uses a word access and checks only mem_write, so the rule that data_width comes from the low two bits of funct3 for memory accesses has no public-port witness.
Prerequisites: store_word_asserts_mem_write: the STORE opcode is already recognized as a memory-writing class through the public mem_write output.
New factor: data_width selection by the funct3 size field
Stimulus: One legal halfword store (sh) with an aligned, small non-negative offset, so that the upper immediate bits seen on funct7 are zero. Relative to the approved word-store case, only the access size changes. Halfword is chosen because its expected width differs from the default word width and also exposes selection of the wrong funct3 bits or reversed bit order.
Support/witness path: None required: data_width is a direct combinational public output of the entity.
Public observations: data_width equals the contract encoding for halfword while the halfword store fields are driven.
Forbidden: Accessing internal signals or hierarchy of the DUT; Using a clock, reset or any port not declared in the entity; Using reserved, illegal, unallocated or malformed instruction encodings; Using a word store as the focal stimulus, since its width equals the default and cannot witness the behavior; Sweeping all funct3 values or enumerating offsets or registers; Re-asserting mem_write or alu_op as newly covered behavior; Adding load, branch, jump or upper-immediate instructions to this case


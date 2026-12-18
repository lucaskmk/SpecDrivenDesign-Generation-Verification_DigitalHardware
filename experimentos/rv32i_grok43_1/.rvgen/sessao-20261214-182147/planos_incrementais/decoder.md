## Publica — incremento 1

Behavior: direct bit slicing of funct3 from instr
Coverage gap: field extraction for funct3
Prerequisites: opcode extraction witnessed
New factor: funct3 field extraction
Stimulus: I-type instruction differing only in funct3 bits from prior test
Support/witness path: none
Public observations: funct3
Forbidden: any other control class; illegal encodings

## Publica — incremento 2

Behavior: direct bit slicing of rd from instr[11:7]
Coverage gap: rd field extraction
Prerequisites: opcode and funct3 extraction already witnessed by passing tests
New factor: extraction of rd register field
Stimulus: RV32I instruction that writes a result to a distinguishable non-zero rd
Support/witness path: 
Public observations: rd output exactly equals the rd field bits from instr
Forbidden: any other control signal or immediate format; non-RV32I encodings

## Publica — incremento 3

Behavior: direct bit slicing of rs1 from instr[19:15]
Coverage gap: rs1 field extraction
Prerequisites: opcode and funct3 extraction already witnessed
New factor: rs1 field extraction from instr
Stimulus: I-type ALU instruction with non-zero rs1 field
Support/witness path: 
Public observations: rs1 output equals the source register field value
Forbidden: any non-RV32I encoding; compound control signals; memory or branch paths

## Publica — incremento 4

Behavior: direct bit slicing of rs2 from instr[24:20]
Coverage gap: rs2 field extraction
Prerequisites: field extraction tests for opcode, funct3, rd, rs1 already passing
New factor: extraction of rs2 field
Stimulus: register-register ALU instruction with distinct non-zero rs2 value
Support/witness path: 
Public observations: rs2 output exactly matches the rs2 field bits of the instruction
Forbidden: any control signal, imm_type, alu_op, or other non-field port; any instruction whose rs2 field is zero or overlaps previously tested fields


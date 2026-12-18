## Publica — incremento 1

Behavior: Expand a legal compressed C.NOP to the canonical RV32 NOP.
Coverage gap: Legal compressed C.NOP decoding
Prerequisites: The existing public-port witness establishes combinational output observation for a 32-bit instruction; no additional support behavior is required.
New factor: Legal compressed C.NOP expansion
Stimulus: Use a legal C.NOP assembly source accepted by assemble_rv32imcb_zicond_zicsr.
Support/witness path: 
Public observations: instr is the canonical RV32 NOP.; is_compressed is asserted.; illegal is deasserted.
Forbidden: Do not require hierarchy or implementation internals.; Do not use reserved, illegal, unallocated, or malformed instruction encodings.

## Publica — incremento 2

Behavior: A legal C.LI expands to ADDI from x0, with the specified destination and sign-extended immediate.
Coverage gap: C.LI expansion
Prerequisites: Compressed-instruction classification and canonical NOP output are witnessed by C.NOP.; 32-bit pass-through and the public output ports are witnessed by the pass-through case.
New factor: C.LI expansion
Stimulus: Use legal assembler source for one C.LI with a nonzero destination and a small positive immediate.
Support/witness path: 
Public observations: is_compressed indicates a 16-bit instruction.; illegal indicates a legal compressed instruction.; instr is the corresponding RV32 ADDI from x0 to the selected destination with the selected immediate.
Forbidden: Do not inspect implementation internals.; Do not use reserved, illegal, unallocated, or malformed encodings.

## Publica — incremento 3

Behavior: Expand C.ADDI to ADDI with rd as both rd and rs1.
Coverage gap: C.ADDI with a nonzero destination, where the destination register is also the first source register.
Prerequisites: Legal compressed expansion and compressed-status reporting have witnesses from C.NOP and C.LI.; A legal 32-bit instruction has a pass-through witness.
New factor: C.ADDI routes its destination register as its first source.
Stimulus: A legal C.ADDI with a nonzero destination and a nonzero immediate.
Support/witness path: None; the focal expansion is directly observable through the declared ports.
Public observations: instr equals the equivalent ADDI expansion.; is_compressed is 1.; illegal is 0.
Forbidden: Do not require implementation internals.; Do not use reserved, illegal, unallocated, or malformed encodings.; Do not claim exhaustive compressed-decode coverage from this case.

## Publica — incremento 4

Behavior: A legal C.EBREAK expands to the 32-bit EBREAK instruction and is not illegal.
Coverage gap: C.EBREAK expansion
Prerequisites: The existing C.NOP test witnesses compressed-instruction handling and the public compressed-status output.; The existing compressed expansion tests witness checking the expanded instruction and illegal status.
New factor: C.EBREAK constant expansion
Stimulus: Use a legal C.EBREAK instruction accepted by the specified assembler.
Support/witness path: 
Public observations: instr equals the 32-bit EBREAK instruction, 0x00100073.; is_compressed equals 1.; illegal equals 0.
Forbidden: Do not inspect implementation internals.; Do not require exhaustive compressed decoding.; Do not count support behavior as newly covered.


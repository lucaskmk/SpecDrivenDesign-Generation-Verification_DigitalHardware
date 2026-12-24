## Publica — incremento 1

Behavior: Each register index output (rd, rs1, rs2, rs3) follows only its own instruction bit slice.
Coverage gap: Register indices: rs1, rs2 and rs3 have no witness, and no test shows that each index output follows only its own bit slice. The smoke test checks rd once, with a single value.
Prerequisites: The smoke test already shows through public ports that driving instr settles combinationally and that rd reflects its slice for one word.
New factor: Independence of register index field extraction
Stimulus: Use legal R4-type fused multiply-add instructions whose four register fields start at distinct values. Vary one register field at a time across the full register index range while the other three stay fixed, and repeat this for each of the four fields.
Support/witness path: No support sequence is needed. The four index outputs are directly observable for each driven instruction word.
Public observations: The index output for the varied field equals the register selected in the instruction.; The other three index outputs keep their fixed values.
Forbidden: Do not access internal signals or hierarchy.; Do not use a clock or reset, since the entity is combinational.; Do not use reserved, illegal or malformed encodings.; Do not take a cartesian product of register values across fields.; Do not add assertions about immediates, control outputs or raw selectors as newly covered behavior.

## Publica — incremento 2

Behavior: The raw selector outputs md_op, rm and mem_funct3 follow funct3.
Coverage gap: Raw selector outputs md_op, rm and mem_funct3 have no witness that each equals the instruction's funct3 field.
Prerequisites: Public-port witnesses already pass for combinational settling after driving instr and for raw field extraction of the register indices (rd, rs1, rs2, rs3).
New factor: funct3 value
Stimulus: Use one legal instruction family whose members cover all eight funct3 values, the integer multiply/divide group. Keep the register indices fixed and distinct, and vary only which member of the group is decoded.
Support/witness path: No support sequence is needed. The decoder is combinational and the three selector outputs are directly observable after settling.
Public observations: For every member of the group, md_op, rm and mem_funct3 each equal that instruction's architectural funct3 value.
Forbidden: Do not use reserved, illegal or malformed encodings. Do not assert control-vector, ex_unit, alu_op, immediate or csr_addr behavior, or count it as covered. Do not repeat the register-index sweep. Do not access internal signals. Do not assume a clock or reset.

## Publica — incremento 3

Behavior: `csr_addr` follows the CSR address field of the instruction.
Coverage gap: CSR address: no test observes `csr_addr`, so nothing shows that it equals instruction bits 31:20 across all twelve bit positions.
Prerequisites: Combinational drive-and-settle observation of public outputs, witnessed by the smoke test; Raw field outputs following their own instruction slice, witnessed by the register index sweep and the funct3 selector test
New factor: CSR address field variation
Stimulus: Use one legal register-form CSR access instruction with fixed, distinct destination and source registers. Vary only the CSR address: a walking one and a walking zero over the full address width, plus the addresses of fflags, mstatus, cycle and mhartid. Read-only and non-existent addresses are legal at this component.
Support/witness path: No support sequence is needed. The focal behavior is directly visible on `csr_addr` once each instruction word is driven and has settled.
Public observations: `csr_addr` equals the CSR address written in each source instruction; A failure message reports the instruction word, the output name, and the expected and observed values
Forbidden: Access to internal signals or hierarchy; Clock or reset handling; Reserved, illegal or malformed instruction encodings; Assertions on CSR control outputs, CSR existence or permissions; Sweeping CSR instruction forms, register indices or funct3 values; Exhaustive enumeration of the CSR address space

## Publica — incremento 4

Behavior: For a legal I-format instruction, `imm` equals the sign-extended 12-bit immediate written in the source.
Coverage gap: I-format immediate: `imm` has no witness yet, including its sign extension from the instruction's top bit into the upper bits.
Prerequisites: Register index outputs follow their own instruction slices (passing register-index sweep).; The upper instruction field, which also carries the I immediate, is observed faithfully through `csr_addr` (passing CSR address sweep).
New factor: Sign extension of the I-format immediate
Stimulus: Use a single legal OP-IMM add-immediate instruction with fixed, distinct, non-zero destination and source registers, and vary only the signed immediate. Cover zero, minus one, the most positive and most negative 12-bit values, a walking one and a walking zero across all 12 immediate bit positions, each written as its legal signed source value.
Support/witness path: None needed. The focal behavior is directly observable on the public `imm` output after combinational settling.
Public observations: `imm` equals the 32-bit two's-complement sign extension of the source immediate for every vector.
Forbidden: Internal signals or hierarchy access; Clock or reset; Reserved, illegal or malformed encodings; S, B, U or J immediate formats; Sweeping opcodes, register indices or funct3; Claiming control-vector outputs as newly covered


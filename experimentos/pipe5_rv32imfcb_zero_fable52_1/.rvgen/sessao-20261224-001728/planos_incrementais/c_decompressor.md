## Publica — incremento 1

Behavior: When the fetched word holds a standard 32-bit instruction, instr_out equals instr_in bit-exact across all 32 bits, is_compressed is '0' and illegal is '0'.
Coverage gap: Length selection for a 32-bit instruction (instr_in low two bits equal to "11"): unconditional pass-through with is_compressed = '0' and illegal = '0'. The current suite only witnesses a quadrant 1 compressed expansion.
Prerequisites: Combinational drive-and-settle observation of all three outputs, already witnessed by the passing C.ADDI expansion test. No other prerequisite is needed, since pass-through involves no field transformation.
New factor: Length selector in the 32-bit class (pass-through instead of expansion).
Stimulus: Drive instr_in with a single legal, uncompressed 32-bit instruction as produced by the assembler (for example a system instruction such as MRET, which has no compressed form), so that both the upper and lower halves of the word carry meaningful non-zero bits. Let the outputs settle combinationally.
Support/witness path: None. The focal behavior is directly observable on instr_out, is_compressed and illegal in the same combinational evaluation.
Public observations: instr_out equals the driven instr_in value on all 32 bits; is_compressed reads 0; illegal reads 0. The assertion message reports expected and observed values in hexadecimal.
Forbidden: Do not use internal signals or hierarchy. Do not use a clock or reset, since the entity has neither. Do not use reserved, illegal or malformed encodings. Do not add compressed-instruction checks, bit-walking sweeps or random batches to this case. Do not remove or weaken the existing C.ADDI assertion.


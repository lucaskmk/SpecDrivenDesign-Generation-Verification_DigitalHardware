## Publica — incremento 1

Behavior: PC advances by 4 on each rising edge for non-control instructions
Coverage gap: sequential PC update after reset
Prerequisites: reset forces instr_addr to 0x00000000
New factor: sequential PC increment
Stimulus: non-control RV32I instruction fetched after reset deassert
Support/witness path: reset deassert followed by one clock edge
Public observations: instr_addr becomes 0x00000004 after first rising edge
Forbidden: branch/jump targets; register file writes; memory transactions

## Publica — incremento 2

Behavior: JAL produces a distinguishable next instr_addr different from pc+4
Coverage gap: PC update selection for control-flow instructions (JAL/JALR/taken branch vs sequential)
Prerequisites: reset forces instr_addr=0; sequential execution advances instr_addr by exactly 4 on each rising edge
New factor: JAL immediate offset changes next PC
Stimulus: single JAL instruction with non-zero distinguishable immediate offset after reset, followed by observation of resulting instr_addr
Support/witness path: reset deassert, one clock edge to reach first instruction address
Public observations: instr_addr after the JAL clock edge equals the computed target address rather than pc+4
Forbidden: any load/store, any register-file write observation, any data bus transaction, any funct3 variation, any rs2 value variation

## Publica — incremento 3

Behavior: write to rd occurs exactly when opcode indicates OP/OP-IMM and result value is observable on subsequent read
Coverage gap: register write selection for OP/OP-IMM class
Prerequisites: reset, sequential PC advance, JAL PC update
New factor: opcode selects register write vs no-write
Stimulus: execute one OP/OP-IMM instruction writing distinguishable value to non-zero rd, followed by read-back instruction
Support/witness path: addi x0,x0,0 (nop) then addi x1,x0,5 then add x2,x1,x0
Public observations: instr_addr sequence shows PC+4 each step; final register state via data path shows x1 holds 5
Forbidden: any load/store/branch/JALR, any internal signal, any illegal encoding


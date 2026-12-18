## Publica — incremento 1

Behavior: Purely combinational decoding of each valid RV32I major opcode (LUI, AUIPC, JAL, JALR, branch, load, store, immediate ALU, register ALU) into its distinct control signal tuple across write enable, operand selection, ALU operation, writeback selection, control-transfer flags, memory write enable, transfer width, and unsigned load control.
Coverage gap: Major opcode discrimination across the nine RV32I instruction classes with simultaneous verification of all eleven public control outputs
Prerequisites: Combinational decoding of a single register ALU operation (SUB) producing the expected ALU operation code is witnessed by test_control_unit_smoke.
New factor: Major opcode discrimination across the nine RV32I instruction classes
Stimulus: Apply one legal representative RV32I instruction from each of the nine major opcode classes—LUI, AUIPC, JAL, JALR, BEQ, LB, SB, ADDI, ADDI-class baseline, wait no: LUI, AUIPC, JAL, JALR, BEQ, LB, SB, ADDI, ADD—while keeping the secondary and tertiary function fields at their baseline zero values so only the major opcode varies across evaluations.
Support/witness path: Direct combinational observation of all eleven public output ports on control_unit; no multi-cycle or external support sequence is needed because every decoded control signal is directly exposed as an output port.
Public observations: Simultaneously observe reg_write, alu_src_a, alu_src_b, alu_op, wb_sel, is_branch, is_jal, is_jalr, mem_write, data_width, and load_unsigned for each major opcode class, confirming mutual distinction across classes (such as LUI versus AUIPC, JAL versus JALR, ADDI versus ADD, and LB versus SB) and inactive defaults on non-selected flags.
Forbidden: Do not test unrecognized, illegal, reserved, or malformed instruction encodings; do not inspect internal architecture signals; do not vary secondary or tertiary function fields away from baseline zero in this case.

## Publica — incremento 2

Behavior: Combinational decoding of store funct3 values into distinct byte, halfword, and word data_width outputs while preserving store control semantics
Coverage gap: Store width decoding across byte, halfword, and word store instructions
Prerequisites: Major opcode discrimination including baseline byte store decoding
New factor: funct3-driven data_width selection within the store opcode
Stimulus: Scenario class applying legal RV32I byte, halfword, and word store instructions using zero immediate offset and zero-indexed source register so the major opcode and funct7 remain constant while only funct3 varies.
Support/witness path: Direct combinational application of instruction fields to opcode, funct3, and funct7 with direct observation of all declared output ports.
Public observations: All eleven output ports match store control semantics, with mem_write asserted, reg_write deasserted, alu_src_a selecting register source, alu_src_b selecting S-immediate, alu_op selecting addition, wb_sel at default, branch and jump flags deasserted, load_unsigned deasserted, and data_width switching distinctly across byte, halfword, and word widths.
Forbidden: Do not test reserved or illegal store funct3 values that have no legal RV32I assembly witness; Do not vary funct7 or mix other major opcodes into this case; Do not reference internal signals or introduce clock-dependent steps

## Publica — incremento 3

Behavior: Decode all six valid RV32I conditional branch instructions so that is_branch remains asserted, state-modifying outputs remain inactive, ALU operand selection stays on register sources, and alu_op switches among subtraction for equality/inequality branches, signed less-than for signed branches, and unsigned less-than for unsigned branches.
Coverage gap: Branch condition class decoding across funct3 (Strategy item 2: BEQ, BNE, BLT, BGE, BLTU, BGEU)
Prerequisites: Major opcode discrimination in lote-001-caso-01.py already verified baseline BRANCH decoding using BEQ with zero funct3 and zero funct7 across all eleven public output ports.
New factor: Branch funct3 decoding for ALU comparison operation selection
Stimulus: A scenario class of legal RV32I conditional branch instructions expressed in assembly across all six branch mnemonics (BEQ, BNE, BLT, BGE, BLTU, BGEU) using register operands and a label offset whose upper immediate bits keep the funct7 field at zero, holding the branch major opcode fixed while isolating the branch condition class.
Support/witness path: None required; control_unit is purely combinational and all decoded control signals are directly observable on the eleven public output ports.
Public observations: Simultaneous observation of all eleven public output ports (reg_write, alu_src_a, alu_src_b, alu_op, wb_sel, is_branch, is_jal, is_jalr, mem_write, data_width, load_unsigned), confirming is_branch is active, reg_write and mem_write remain inactive, ALU inputs select register operands, and alu_op separates equality/inequality, signed comparison, and unsigned comparison branches.
Forbidden: Do not test reserved or illegal branch funct3 encodings, do not mix non-branch opcodes or funct7 variations into this case, do not reference internal signals or hierarchy, and do not reference clock or reset.

## Publica — incremento 4

Behavior: Combinational decoding of the RV32I load funct3 field to drive data_width for byte, halfword, and word transfers together with load_unsigned for signed versus zero-extended sub-word loads while keeping load ALU and writeback controls constant.
Coverage gap: Load width and sign/zero-extension decoding across LB, LH, LW, LBU, and LHU (Test strategy item 3)
Prerequisites: Major opcode discrimination establishing baseline LB load decoding (lote-001-caso-01)
New factor: Load funct3 decoding for memory transfer width with load_unsigned extension selection
Stimulus: A sequence of legal RV32I load instructions covering one representative of each valid load mnemonic (signed byte load, signed halfword load, word load, unsigned byte load, unsigned halfword load) with zero immediate offset so funct7 stays zero while only funct3 varies across the load opcode class.
Support/witness path: Assembled legal load instructions provide opcode, funct3, and funct7 directly on the public input ports, with all eleven public output ports observed after combinational settling.
Public observations: For every valid load instruction, reg_write is asserted, alu_src_a selects rs1, alu_src_b selects the I-immediate, alu_op selects addition, wb_sel selects memory load data, and is_branch, is_jal, is_jalr, and mem_write remain deasserted.; Across signed loads (LB, LH, LW), load_unsigned remains deasserted while data_width takes distinct byte, halfword, and word values.; For byte and halfword widths, LBU and LHU assert load_unsigned while matching the byte and halfword data_width values of LB and LH respectively.
Forbidden: Do not test reserved or illegal load funct3 values; Do not test funct7 aliasing or non-load instructions in this case; Do not inspect internal signals or introduce clock/reset stimuli


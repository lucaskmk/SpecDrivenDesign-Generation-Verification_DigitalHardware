## Publica — incremento 1

Behavior: When illegal, ecall, and ebreak are all deasserted and the opcode/funct3/data_addr combination does not trigger a misalignment cause, the aggregator must report trap deasserted, cause equal to the default zero code, and mtval equal to the default zero value, irrespective of the sentinel values on pc, instr_fetch, and data_addr.
Coverage gap: The idle control class (no cause active) lacks a public-port witness. The current suite only witnesses the ecall class (V1).
Prerequisites: None; idle is the baseline vector and does not depend on any prior witness.
New factor: idle
Stimulus: All three cause inputs (illegal, ecall, ebreak) deasserted; opcode driven to a value outside the load and store opcodes; funct3 and data_addr driven to values that do not trigger misalignment; pc and instr_fetch driven to pairwise-distinct sentinel values.
Support/witness path: None; single vector with all causes deasserted.
Public observations: trap deasserted; cause equals the default zero code (0x00000000); mtval equals the default zero value (0x00000000).
Forbidden: Do not assert illegal, ecall, or ebreak; do not drive a load or store opcode with a misaligned address; do not inspect internal signals or require implementation internals.

## Publica — incremento 2

Behavior: When ebreak is asserted and no higher-priority cause is active, the aggregator selects cause 0x03 and routes pc as mtval, distinguishing it from the constant-zero mtval of ECALL and the instr_fetch mtval of illegal.
Coverage gap: EBREAK cause selection with mtval routed from pc (V2)
Prerequisites: Idle baseline (V0) and ECALL selection (V1) already have passing witnesses; EBREAK is the next rank in the priority chain and requires no additional state or combined control classes.
New factor: EBREAK cause selection
Stimulus: Drive ebreak=1 with all other cause inputs deasserted; use opcode=0x33 (non-load/store) so no misalignment predicate fires; drive the pairwise-distinct sentinels pc=0x0000001C, instr_fetch=0xDEADBEEF, data_addr=0x80000000 so that a wrong mtval source cannot pass.
Support/witness path: None; this is a single-cause isolation vector with no support sequence required.
Public observations: trap=1, cause=0x00000003, mtval=0x0000001C; additionally verify cause(31)='0' and exact 32-bit equality of cause and mtval.
Forbidden: Do not inspect internal signals or require instruction-internal selector encodings; do not drive ecall or illegal simultaneously (that would be a priority-collision case, not an isolated EBREAK witness); do not use opcode=0x03 or 0x23 (that would introduce misalignment predicates and compound the focal behavior).

## Publica — incremento 3

Behavior: With illegal asserted alone and every other cause deasserted, the aggregator asserts trap, reports the illegal-instruction cause code with bit 31 = '0', and routes the raw instr_fetch word as mtval, distinct from the pc sentinel and from the constant-zero ECALL mtval.
Coverage gap: Illegal-instruction cause selection (the cause-2 class) with mtval routed from the raw fetch word; no public-port witness yet exists for the illegal cause class or for the instr_fetch mtval source.
Prerequisites: The idle baseline witness (all causes deasserted, trap/cause/mtval at defaults) already passes and establishes the pairwise-distinct sentinel convention on pc, instr_fetch and data_addr. The ecall and ebreak witnesses establish that a single asserted cause selects its own code and mtval source. No misalignment predicate or priority collision is required for this case.
New factor: illegal-instruction cause selection
Stimulus: Drive the illegal cause input asserted alone while ecall and ebreak are deasserted; hold opcode/funct3/data_addr at the non-load/store, non-misalignment baseline used by the idle witness; hold the pairwise-distinct sentinel values on pc, instr_fetch and data_addr.
Support/witness path: No support sequence is needed: the illegal cause is directly observable through trap, cause and mtval. The already-passing idle baseline is the only prior witness and supplies the sentinel convention; it is not counted as newly covered.
Public observations: trap asserted; cause equals the illegal-instruction code with bit 31 = '0'; mtval equals the raw fetch-word sentinel, distinct from the pc sentinel and from the zero constant.
Forbidden: Do not assert or inspect any instruction-internal selector encoding; do not require implementation internals; do not exercise X/U/Z inputs; do not select reserved, illegal, unallocated or malformed instruction encodings as a coverage gap; do not combine illegal with a load/store misalignment predicate in this case (that is a separate priority-collision class).

## Publica — incremento 4

Behavior: A load halfword-class access at an odd effective address selects the load-misalignment cause and routes the effective address to mtval.
Coverage gap: load address misalignment cause selection with effective-address routing
Prerequisites: idle no-cause baseline witness
New factor: load address misalignment cause selection
Stimulus: Idle cause baseline with a load halfword-class access whose effective address has its least significant bit set.
Support/witness path: Direct public observation; no support sequence is required.
Public observations: trap asserted; cause equals the load-address-misaligned cause code; mtval equals the driven effective address; cause bit 31 is zero
Forbidden: Do not require implementation internals; Do not assert or inspect instruction-internal selector encodings; Do not use reserved, illegal, unallocated, or malformed instruction encodings; Do not count already-witnessed idle, ECALL, EBREAK, or illegal behavior as newly covered


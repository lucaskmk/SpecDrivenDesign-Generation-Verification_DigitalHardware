## Publica — incremento 1

Behavior: At a rising edge with reset released and write_en asserted to a non-zero rd_addr, x[rd_addr] becomes write_data; the change is observable through a public read port.
Coverage gap: WRITE operation: a qualifying synchronous write (reset released, write_en asserted, non-zero rd_addr) has no public-port witness that write_data is committed to the selected architectural register and later read back.
Prerequisites: Asynchronous reset clear is already witnessed by reset_forces_zero_outputs; reset assertion/release is used only as support to establish the all-zero state. No prior write, read-routing, x0, write_en-hold, or edge-polarity evidence is assumed.
New factor: synchronous write commit at a rising edge
Stimulus: Scenario class: from the reset-cleared state, with reset released, drive write_en asserted, a non-zero rd_addr, and a distinguishable non-zero write_data; allow the qualifying rising edge; then select that same register on rs1_addr and sample.
Support/witness path: Support: assert and release reset to establish the zero state (already covered; not counted as new). Witness: after the committing edge, set rs1_addr to the written register and read rs1_data without requiring another clock edge.
Public observations: After the committing edge, rs1_data equals the presented write_data; this is the only new fact asserted in this case.
Forbidden: Do not inspect internal register arrays or require implementation internals; do not sweep all registers; do not claim x0 write-ignore, write_en hold, edge polarity, port routing, reset priority over writes, or data-pattern verbatim behavior; do not use hex/binary literals, instruction encodings, Python/Cocotb code, or more than one new factor; do not add pre-edge visibility or hold-level claims; no reserved/illegal/unallocated/malformed RV32I encodings are a gap.

## Publica — incremento 2

Behavior: A qualifying synchronous write attempt targeting register x0 commits no architectural state; a subsequent read of address x0 still returns the all-zero 32-bit word.
Coverage gap: Write to x0 is ignored / x0 hardwired to zero (edge case from T2/T13): no public-port witness yet shows that a write_en='1' committing-edge write with rd_addr=x0 leaves x0 reading as the all-zero word.
Prerequisites: Already passing public-port witnesses: asynchronous reset clear forces zero outputs, and a synchronous write to a nonzero register is committed and observable on rs1. These establish the zero state and the normal write path needed to make the x0 write-ignore meaningful.
New factor: rd_addr = x0 write-ignore only
Stimulus: Scenario class: after the support reset has established the all-zero state and reset is released, present a write with write_en asserted, rd_addr selecting x0, and a distinguishable nonzero write_data at a committing clock edge; then select address x0 on a read port with the clock held constant and observe the read data.
Support/witness path: Support only: use the already-witnessed asynchronous reset clear to establish zero state. The normal nonzero-register write commit is also already witnessed and is not counted again. Focal witness: the read of x0 after the attempted x0 write, with no further clock edge required for the read.
Public observations: The read port addressed to x0 returns the all-zero 32-bit word after the attempted x0 write; no nonzero written value appears at x0.
Forbidden: Do not inspect internal register arrays or implementation signals; do not enumerate all registers or all data patterns; do not vary write_en, read port, or write_data pattern in the same case; do not count the support reset or the already-witnessed normal write as new coverage; do not treat different literals of the existing rs1 write test as the new factor; do not use reserved, illegal, or malformed encodings.

## Publica — incremento 3

Behavior: HOLD: with rst deasserted, write_en='0' at a rising edge leaves the previously written register unchanged
Coverage gap: T5 HOLD half: write_en='0' at a qualifying rising edge must cause no architectural state change; the current suite only witnesses write_en='1' commits and a reset-dominated write_en='0' interval.
Prerequisites: asynchronous reset clear with zero outputs on both read ports (passing); synchronous rising-edge write commit to a nonzero register visible through a public read port (passing)
New factor: write_en='0' no-commit/hold at a rising edge
Stimulus: Scenario class: after reset, use a support write of Vold to a nonzero register r on a qualifying rising edge; then present write_en='0' with the same rd_addr=r but a different write_data=Vnew on the next qualifying rising edge, with rst deasserted; select r on the read ports after that edge.
Support/witness path: assert rst to clear state (support) -> release rst -> commit Vold to r on a rising edge (support, already witnessed) -> focal write_en='0', rd_addr=r, write_data=Vnew on a rising edge -> read r through public read ports
Public observations: after the focal write_en='0' edge, rs1_data = Vold when rs1_addr = r; with rs1_addr = rs2_addr = r, rs2_data = Vold as well; neither read port shows Vnew
Forbidden: do not use x0 as the focal target; do not change rd_addr between the support write and the focal held write; do not assert reset priority, edge polarity, routing, overwrite, or non-interference in this case; do not enumerate registers or data patterns; do not use internal signals or implementation details; do not count the support reset/write as newly covered; do not put hex/binary encodings, Python, Cocotb code, or counted clock-edge steps in the stimulus

## Publica — incremento 4

Behavior: Asynchronous active-high reset has priority over write_en and clk and prevents any architectural write commit.
Coverage gap: Reset priority over the synchronous write port (strategy T1/T9 edge): the current reset witness drives write_en='0', so there is no public-port evidence that rst='1' blocks a write even when write_en='1' and clock activity is present, nor that the target remains zero after asynchronous reset release.
Prerequisites: reset_forces_zero_outputs already witnesses that rst='1' forces both read ports to the zero word without a clock edge; synchronous_write_commit_is_visible_on_rs1 already witnesses that the same class of write commits when rst='0', serving as the positive control already present in the suite
New factor: reset priority over write commit
Stimulus: Scenario class: with reset asserted, present an asserted write enable to a nonzero target register together with a nonzero data word while clock activity is allowed; then release reset asynchronously without any new write and select that target on the public read ports.
Support/witness path: Support only: rely on the already-passing asynchronous reset clear to establish the all-zero state and on the already-passing synchronous write as the positive control that this write class is otherwise committable; neither support behavior is counted as newly covered. Witness: while rst is asserted with write_en asserted and clock activity present, read the target; after deasserting rst with no intervening commit, read the same target again on both public read ports.
Public observations: While rst is asserted, the selected target reads the zero word on rs1_data and rs2_data despite write_en being asserted; After rst is released asynchronously and before any new write, the same target still reads the zero word on both rs1_data and rs2_data; The nonzero write_data presented during reset never becomes visible through either public read port
Forbidden: Do not inspect internal registers, arrays, or hierarchy; use only declared ports; Do not count the support reset clear or support write commit as newly covered; Do not add a post-release normal write in the same case, because that would compound reset priority with another behavior; Do not sweep all 32 addresses exhaustively; one nonzero target is enough for this edge; Do not use write_en='0' as the focal stimulus, since hold behavior is already witnessed; Do not use std_logic values other than '0' and '1'


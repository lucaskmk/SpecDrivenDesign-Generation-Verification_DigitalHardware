# test_pc_logic_regressao_04.py
#
# Regression module for entity pc_logic (combinational next-PC selector).
#
# Reported failure: the next-PC mux process omitted pc_src from its
# sensitivity list. A transition in which only the selector changed - while
# pc+imm_b, (rs1+imm_i)&0xFFFFFFFE and pc+imm_j all evaluated to the same
# numeric value - left next_pc holding the previously selected target. The
# CPU committed that stale value into pc, instr_addr diverged from the
# executed program counter, the halt loop (JAL x0,0) was never observed, and
# the validator reported "PC=?; cycle=? {}".
#
# pc_src encoding (component contract):
#   0x0 -> "00" sequential / not-taken : next_pc = pc + 4
#   0x1 -> "01" taken branch           : next_pc = pc + imm_b
#   0x2 -> "10" JALR                   : next_pc = (rs1_data + imm_i) & 0xFFFFFFFE
#   0x3 -> "11" JAL                    : next_pc = pc + imm_j

import cocotb
from cocotb.triggers import Timer

SETTLE = Timer(1, unit="ns")


async def drive(dut, pc, imm_i, imm_b, imm_j, rs1_data, pc_src):
    """Drive every input port and let the combinational outputs settle."""
    dut.pc.value = pc
    dut.imm_i.value = imm_i
    dut.imm_b.value = imm_b
    dut.imm_j.value = imm_j
    dut.rs1_data.value = rs1_data
    dut.pc_src.value = pc_src
    await SETTLE


@cocotb.test()
async def test_pc_src_only_transition(dut):
    """Exact failure evidence: next_pc must follow pc_src when only the
    selector changes and every candidate target stays constant.

    Distinguishing set S makes all four targets pairwise distinct:
      pc+4 = 0x00001004, JAL = 0x00001010, branch = 0x00001020,
      JALR = 0x00002030.
    With the buggy sensitivity list the internal target signals never change
    again after the first evaluation, so selector-only transitions leave
    next_pc stale.
    """
    pc = 0x00001000
    imm_i = 0x00000030
    imm_b = 0x00000020
    imm_j = 0x00000010
    rs1_data = 0x00002000

    # Baseline: JAL selected.
    await drive(dut, pc, imm_i, imm_b, imm_j, rs1_data, 0x3)
    assert int(dut.next_pc.value) == 0x00001010, (
        f"pc_src=0x3 (JAL): expected next_pc=0x00001010, "
        f"observed 0x{int(dut.next_pc.value):08X}"
    )
    assert int(dut.pc_plus4.value) == 0x00001004, (
        f"pc_plus4 must be 0x00001004, "
        f"observed 0x{int(dut.pc_plus4.value):08X}"
    )

    # Selector-only transition to JALR (operands unchanged).
    dut.pc_src.value = 0x2
    await SETTLE
    assert int(dut.next_pc.value) == 0x00002030, (
        f"pc_src=0x2 (JALR) after selector-only change: expected "
        f"next_pc=0x00002030, observed 0x{int(dut.next_pc.value):08X}"
    )
    assert int(dut.pc_plus4.value) == 0x00001004, (
        f"pc_plus4 must stay 0x00001004, "
        f"observed 0x{int(dut.pc_plus4.value):08X}"
    )

    # Selector-only transition to taken branch.
    dut.pc_src.value = 0x1
    await SETTLE
    assert int(dut.next_pc.value) == 0x00001020, (
        f"pc_src=0x1 (branch) after selector-only change: expected "
        f"next_pc=0x00001020, observed 0x{int(dut.next_pc.value):08X}"
    )
    assert int(dut.pc_plus4.value) == 0x00001004, (
        f"pc_plus4 must stay 0x00001004, "
        f"observed 0x{int(dut.pc_plus4.value):08X}"
    )

    # Selector-only transition back to sequential.
    dut.pc_src.value = 0x0
    await SETTLE
    assert int(dut.next_pc.value) == 0x00001004, (
        f"pc_src=0x0 (sequential) after selector-only change: expected "
        f"next_pc=0x00001004, observed 0x{int(dut.next_pc.value):08X}"
    )
    assert int(dut.pc_plus4.value) == 0x00001004, (
        f"pc_plus4 must stay 0x00001004, "
        f"observed 0x{int(dut.pc_plus4.value):08X}"
    )

    # Selector-only transition back to JAL.
    dut.pc_src.value = 0x3
    await SETTLE
    assert int(dut.next_pc.value) == 0x00001010, (
        f"pc_src=0x3 (JAL) after selector-only change: expected "
        f"next_pc=0x00001010, observed 0x{int(dut.next_pc.value):08X}"
    )
    assert int(dut.pc_plus4.value) == 0x00001004, (
        f"pc_plus4 must stay 0x00001004, "
        f"observed 0x{int(dut.pc_plus4.value):08X}"
    )


@cocotb.test()
async def test_jal_halt_loop(dut):
    """Halt loop (JAL x0,0): pc_src=0x3 with imm_j=0x00000000 must reproduce
    the same PC on consecutive evaluations - the stop condition the validator
    detects. Covers a non-zero PC and the reset vector.
    """
    await drive(dut, 0x00001000, 0x00000000, 0x00000000, 0x00000000,
               0x00000000, 0x3)
    assert int(dut.next_pc.value) == 0x00001000, (
        f"halt JAL x0,0 at pc=0x00001000: expected next_pc=0x00001000, "
        f"observed 0x{int(dut.next_pc.value):08X}"
    )
    assert int(dut.pc_plus4.value) == 0x00001004, (
        f"pc_plus4 must be 0x00001004, "
        f"observed 0x{int(dut.pc_plus4.value):08X}"
    )

    await drive(dut, 0x00000000, 0x00000000, 0x00000000, 0x00000000,
               0x00000000, 0x3)
    assert int(dut.next_pc.value) == 0x00000000, (
        f"halt JAL x0,0 at pc=0x00000000: expected next_pc=0x00000000, "
        f"observed 0x{int(dut.next_pc.value):08X}"
    )
    assert int(dut.pc_plus4.value) == 0x00000004, (
        f"pc_plus4 must be 0x00000004, "
        f"observed 0x{int(dut.pc_plus4.value):08X}"
    )

    # Consecutive evaluation with constant PC reproduces the same PC.
    await drive(dut, 0x00001000, 0x00000000, 0x00000000, 0x00000000,
               0x00000000, 0x3)
    assert int(dut.next_pc.value) == 0x00001000, (
        f"halt loop must reproduce pc=0x00001000, "
        f"observed 0x{int(dut.next_pc.value):08X}"
    )


@cocotb.test()
async def test_jalr_bit0_clearing(dut):
    """JALR path (pc_src=0x2): bit 0 of (rs1_data + imm_i) is unconditionally
    cleared. Covers odd sums from either operand, an even sum that passes
    through, and a wrap to zero before the mask.
    """
    pc = 0x00001000

    # Odd sum from rs1_data: 0x00002001 + 0x00000000 -> 0x00002000.
    await drive(dut, pc, 0x00000000, 0x00000000, 0x00000000, 0x00002001, 0x2)
    assert int(dut.next_pc.value) == 0x00002000, (
        f"JALR odd sum from rs1: expected next_pc=0x00002000, "
        f"observed 0x{int(dut.next_pc.value):08X}"
    )

    # Odd sum from imm_i: 0x00002000 + 0x00000001 -> 0x00002000.
    await drive(dut, pc, 0x00000001, 0x00000000, 0x00000000, 0x00002000, 0x2)
    assert int(dut.next_pc.value) == 0x00002000, (
        f"JALR odd sum from imm_i: expected next_pc=0x00002000, "
        f"observed 0x{int(dut.next_pc.value):08X}"
    )

    # Even sum passes through unchanged: 0x00002003 + 0x00000001 -> 0x00002004.
    await drive(dut, pc, 0x00000001, 0x00000000, 0x00000000, 0x00002003, 0x2)
    assert int(dut.next_pc.value) == 0x00002004, (
        f"JALR even sum: expected next_pc=0x00002004, "
        f"observed 0x{int(dut.next_pc.value):08X}"
    )

    # Wrap before mask: 0xFFFFFFFF + 0x00000001 -> 0x00000000.
    await drive(dut, pc, 0x00000001, 0x00000000, 0x00000000, 0xFFFFFFFF, 0x2)
    assert int(dut.next_pc.value) == 0x00000000, (
        f"JALR wrap before mask: expected next_pc=0x00000000, "
        f"observed 0x{int(dut.next_pc.value):08X}"
    )
    assert int(dut.pc_plus4.value) == 0x00001004, (
        f"pc_plus4 must stay 0x00001004, "
        f"observed 0x{int(dut.pc_plus4.value):08X}"
    )


@cocotb.test()
async def test_sequential_operand_isolation(dut):
    """Sequential path (pc_src=0x0) must ignore every immediate and rs1_data;
    next_pc stays pc+4 even with hostile non-default operands.
    """
    await drive(dut, 0x00001000, 0x00000001, 0xDEADBEEF, 0x12345678,
               0xA5A5A5A5, 0x0)
    assert int(dut.next_pc.value) == 0x00001004, (
        f"pc_src=0x0 with hostile operands: expected next_pc=0x00001004, "
        f"observed 0x{int(dut.next_pc.value):08X}"
    )
    assert int(dut.pc_plus4.value) == 0x00001004, (
        f"pc_plus4 must be 0x00001004, "
        f"observed 0x{int(dut.pc_plus4.value):08X}"
    )


@cocotb.test()
async def test_pc_plus4_wrap(dut):
    """pc_plus4 is always-on and wraps modulo 2^32; on pc_src=0x0 next_pc
    tracks it.
    """
    await drive(dut, 0xFFFFFFFC, 0x00000000, 0x00000000, 0x00000000,
               0x00000000, 0x0)
    assert int(dut.pc_plus4.value) == 0x00000000, (
        f"pc=0xFFFFFFFC: expected pc_plus4=0x00000000, "
        f"observed 0x{int(dut.pc_plus4.value):08X}"
    )
    assert int(dut.next_pc.value) == 0x00000000, (
        f"pc=0xFFFFFFFC, pc_src=0x0: expected next_pc=0x00000000, "
        f"observed 0x{int(dut.next_pc.value):08X}"
    )

    await drive(dut, 0xFFFFFFFF, 0x00000000, 0x00000000, 0x00000000,
               0x00000000, 0x0)
    assert int(dut.pc_plus4.value) == 0x00000003, (
        f"pc=0xFFFFFFFF: expected pc_plus4=0x00000003, "
        f"observed 0x{int(dut.pc_plus4.value):08X}"
    )
    assert int(dut.next_pc.value) == 0x00000003, (
        f"pc=0xFFFFFFFF, pc_src=0x0: expected next_pc=0x00000003, "
        f"observed 0x{int(dut.next_pc.value):08X}"
    )

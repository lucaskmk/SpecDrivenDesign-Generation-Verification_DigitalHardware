import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_pc_unit_first_edge_after_reset_release(dut):
    """After rst is released mid-cycle, pc holds 0x00000000 until the first
    rising edge, which commits pc + 4 = 0x00000004 with all controls at 0."""
    imm_value = 0x00000100
    jalr_value = 0x00002000

    # Drive every input to a known value. The clock starts low so that the
    # reset release below happens well away from any rising edge.
    dut.clk.value = 0
    dut.rst.value = 1
    dut.imm.value = imm_value
    dut.jalr_target.value = jalr_value
    dut.is_jal.value = 0
    dut.is_jalr.value = 0
    dut.branch_taken.value = 0
    await Timer(1, unit="ns")

    # Support: reset is active, pc must already be 0x00000000.
    pc_val = int(dut.pc.value)
    assert pc_val == 0x00000000, (
        f"Reset precondition mismatch: expected pc=0x00000000, "
        f"observed pc=0x{pc_val:08X}"
    )

    # A full clock cycle while in reset keeps the clock activity realistic,
    # then leave the clock low.
    await Timer(4, unit="ns")
    dut.clk.value = 1
    await Timer(5, unit="ns")
    dut.clk.value = 0
    await Timer(2, unit="ns")

    # Release reset in the middle of the low phase, away from any rising edge.
    dut.rst.value = 0
    await Timer(2, unit="ns")

    # pc must still be 0x00000000 before the first rising edge after release.
    pc_before = int(dut.pc.value)
    assert pc_before == 0x00000000, (
        f"pc after reset release before first edge: expected 0x00000000, "
        f"observed 0x{pc_before:08X}"
    )

    # A little more time with no edge: pc must remain unchanged.
    await Timer(2, unit="ns")
    pc_hold = int(dut.pc.value)
    assert pc_hold == 0x00000000, (
        f"pc must hold without a clock edge: expected 0x00000000, "
        f"observed 0x{pc_hold:08X}"
    )

    # First rising edge after reset release.
    dut.clk.value = 1
    await Timer(1, unit="ns")

    pc_after = int(dut.pc.value)
    assert pc_after == 0x00000004, (
        f"pc after first rising edge with all controls 0: expected "
        f"0x00000004, observed 0x{pc_after:08X}"
    )
    assert pc_after != imm_value, (
        f"pc must not follow imm: imm=0x{imm_value:08X}, "
        f"observed pc=0x{pc_after:08X}"
    )
    assert pc_after != jalr_value, (
        f"pc must not follow jalr_target: jalr_target=0x{jalr_value:08X}, "
        f"observed pc=0x{pc_after:08X}"
    )
    assert pc_after != 0x00000000, (
        f"pc must have advanced from 0x00000000, observed 0x{pc_after:08X}"
    )

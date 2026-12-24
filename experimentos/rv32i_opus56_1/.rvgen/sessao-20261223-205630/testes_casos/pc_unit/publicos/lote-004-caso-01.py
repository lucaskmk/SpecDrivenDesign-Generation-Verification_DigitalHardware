import cocotb
from cocotb.triggers import Timer


MASK32 = 0xFFFFFFFF


@cocotb.test()
async def test_pc_plus4_tracks_current_pc(dut):
    """pc_plus4 exposes the current pc plus four, not the next pc plus four."""

    async def rising_edge_and_settle():
        """Apply one full low phase, then one rising edge, and let it settle."""
        dut.clk.value = 0
        await Timer(5, unit="ns")
        dut.clk.value = 1
        await Timer(1, unit="ns")

    def check_pc_plus4(label, expected_pc):
        """Confirm the current pc, then compare pc_plus4 against it."""
        observed_pc = int(dut.pc.value)
        assert observed_pc == expected_pc, (
            f"{label}: prerequisite pc expected 0x{expected_pc:08X}, "
            f"observed 0x{observed_pc:08X}"
        )

        expected_plus4 = (observed_pc + 4) & MASK32
        observed_plus4 = int(dut.pc_plus4.value)
        assert observed_plus4 == expected_plus4, (
            f"{label}: with pc=0x{observed_pc:08X}, expected "
            f"pc_plus4=0x{expected_plus4:08X}, "
            f"observed 0x{observed_plus4:08X}"
        )

    # Define every input. The constant imm differs from four, so pc_target
    # cannot be mistaken for pc_plus4.
    dut.clk.value = 0
    dut.is_jal.value = 0
    dut.is_jalr.value = 0
    dut.branch_taken.value = 0
    dut.imm.value = 0x00000040
    dut.jalr_sum.value = 0x00000200
    dut.rst.value = 1
    await Timer(1, unit="ns")

    # Reset holds pc at zero.
    check_pc_plus4("during reset", 0x00000000)

    # Release reset while clk is stably low, away from any clock transition.
    dut.rst.value = 0
    await Timer(1, unit="ns")

    # Sequential execution supplies the nonzero pc values.
    for expected_pc in (0x00000004, 0x00000008, 0x0000000C):
        await rising_edge_and_settle()
        check_pc_plus4("sequential execution", expected_pc)

import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_reset_forces_pc_to_zero(dut):
    """Asynchronous reset drives pc to 0x00000000 without a clock edge."""
    # Drive every input to a known value; clk is held low, so no edge occurs.
    dut.clk.value = 0
    dut.is_jal.value = 0
    dut.is_jalr.value = 0
    dut.branch_taken.value = 0
    dut.imm.value = 0x00000000
    dut.jalr_sum.value = 0x00000000
    dut.rst.value = 1

    await Timer(1, unit="ns")

    expected = 0x00000000
    assert dut.pc.value == expected, (
        f"reset: expected pc=0x{expected:08X}, observed pc={dut.pc.value}"
    )

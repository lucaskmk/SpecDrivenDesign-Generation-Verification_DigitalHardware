import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_reset_deassertion_preserves_cleared_outputs(dut):
    dut.clk.value = 0
    dut.rst.value = 1
    dut.enable.value = 0
    dut.flush.value = 0
    dut.pc_in.value = 0x00000000
    dut.instr_in.value = 0x00000000

    # Allow asynchronous reset to establish the cleared entry.
    await Timer(1, unit="ns")

    dut.rst.value = 0
    await Timer(1, unit="ns")

    observed = (
        int(dut.pc_out.value),
        int(dut.instr_out.value),
        int(dut.valid_out.value),
    )
    expected = (0x00000000, 0x00000013, 0)
    assert observed == expected, (
        f"Expected outputs to remain cleared after reset deassertion "
        f"(0x00000000, 0x00000013, 0), observed "
        f"(0x{observed[0]:08X}, 0x{observed[1]:08X}, {observed[2]})"
    )

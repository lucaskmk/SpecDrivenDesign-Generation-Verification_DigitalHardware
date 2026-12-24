import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_reset_masks_bypass(dut):
    """An active reset forces zero on a read port that matches a pending write."""
    pending = 0xDEADBEEF
    expected = 0x00000000

    # clk is held low throughout: the masking must not require a clock edge.
    dut.clk.value = 0
    dut.rst.value = 1
    dut.rs1_addr.value = 0x05
    dut.rs2_addr.value = 0x00
    dut.we.value = 1
    dut.rd_addr.value = 0x05
    dut.rd_data.value = pending

    await Timer(1, unit="ns")

    observed = int(dut.rs1_data.value)
    assert observed == expected, (
        f"rs1_data not masked by active reset with pending write "
        f"0x{pending:08X} to x5: expected 0x{expected:08X}, "
        f"observed 0x{observed:08X}"
    )

import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_reset_clears_read_port(dut):
    """While rst is high, a nonzero register address reads as zero."""
    dut.clk.value = 0
    dut.we.value = 0
    dut.rs1_addr.value = 0x1F
    dut.rs2_addr.value = 0x00
    dut.rd_addr.value = 0x00
    dut.rd_data.value = 0x00000000
    dut.rst.value = 1

    await Timer(1, unit="ns")

    observed = dut.rs1_data.value
    assert observed == 0x00000000, (
        f"rs1_data during reset: expected 0x00000000, observed {observed}"
    )

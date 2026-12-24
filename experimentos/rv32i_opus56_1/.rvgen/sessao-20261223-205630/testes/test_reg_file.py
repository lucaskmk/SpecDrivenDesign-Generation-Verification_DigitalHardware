import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_reset_clears_read_port(dut):
    """Smoke test: asynchronous reset makes a nonzero register read as zero."""
    # Drive every input to a known value; clk stays low, so no edge occurs.
    dut.clk.value = 0
    dut.rst.value = 0
    dut.we.value = 0
    dut.rs1_addr.value = 0x01
    dut.rs2_addr.value = 0x1F
    dut.rd_addr.value = 0x00
    dut.rd_data.value = 0x00000000
    await Timer(1, unit="ns")

    # Assert the asynchronous reset without any clock edge.
    dut.rst.value = 1
    await Timer(1, unit="ns")

    expected = 0x00000000
    observed = dut.rs1_data.value
    assert observed == expected, (
        f"SMOKE reset: rst=1 we=0 rs1_addr=0x01 rs2_addr=0x1F rd_addr=0x00: "
        f"expected rs1_data=0x{expected:08X}, observed rs1_data={observed}"
    )

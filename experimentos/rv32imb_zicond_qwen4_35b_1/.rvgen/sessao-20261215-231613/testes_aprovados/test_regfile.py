import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_reset_forces_zero_read(dut):
    # Drive every declared input port to a known value.
    dut.clk.value = 0
    dut.rst.value = 1
    dut.rs1_addr.value = 0x1F
    dut.rs2_addr.value = 0x05
    dut.rd_addr.value = 0x0A
    dut.rd_write.value = 0
    dut.rd_data.value = 0xDEADBEEF

    # Reset is active-high and asynchronous: the read ports are forced to
    # zero combinationally, so no rising edge of clk is needed.
    await Timer(1, unit="ns")

    assert int(dut.rs1_data.value) == 0x00000000, (
        "expected rs1_data = 0x00000000 while rst = 1, "
        "observed 0x{:08X}".format(int(dut.rs1_data.value))
    )

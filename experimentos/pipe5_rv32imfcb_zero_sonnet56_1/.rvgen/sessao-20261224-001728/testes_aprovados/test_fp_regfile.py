import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def smoke_reset_clears_read_ports(dut):
    """While rst is high, all three read ports output zero."""
    dut.clk.value = 0
    dut.rst.value = 1
    dut.we.value = 0
    dut.waddr.value = 0x00
    dut.wdata.value = 0x00000000
    dut.raddr1.value = 0x00
    dut.raddr2.value = 0x01
    dut.raddr3.value = 0x1F

    await Timer(1, unit="ns")

    observed = (
        int(dut.rdata1.value),
        int(dut.rdata2.value),
        int(dut.rdata3.value),
    )
    expected = (0x00000000, 0x00000000, 0x00000000)
    assert observed == expected, (
        "read ports during reset: expected "
        f"{[f'0x{v:08X}' for v in expected]}, observed "
        f"{[f'0x{v:08X}' for v in observed]}"
    )

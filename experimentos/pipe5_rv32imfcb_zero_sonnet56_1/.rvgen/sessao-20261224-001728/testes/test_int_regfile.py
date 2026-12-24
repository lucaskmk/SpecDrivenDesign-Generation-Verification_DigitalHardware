import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def smoke_write_through_bypass(dut):
    """A pending write to x5 is visible on read port 1 in the same cycle."""
    dut.clk.value = 0
    dut.rst.value = 0
    dut.we.value = 1
    dut.waddr.value = 0x05
    dut.wdata.value = 0x13579BDF
    dut.raddr1.value = 0x05
    dut.raddr2.value = 0x00

    await Timer(1, unit="ns")

    observed = int(dut.rdata1.value)
    assert observed == 0x13579BDF, (
        f"bypass on rdata1: expected 0x13579BDF, observed 0x{observed:08X}"
    )

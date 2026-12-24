import cocotb
from cocotb.triggers import Timer


async def settle():
    """Let combinational outputs and clock edges propagate."""
    await Timer(1, unit="ns")


@cocotb.test()
async def committed_write_is_retained(dut):
    """A value written on a rising edge stays stored after write enable drops."""
    target = 0x0D
    data = 0xC3A55A3C

    # Drive every input to a known value, with reset asserted and clock low.
    dut.clk.value = 0
    dut.rst.value = 1
    dut.we.value = 0
    dut.waddr.value = 0x00
    dut.wdata.value = 0x00000000
    dut.raddr1.value = target
    dut.raddr2.value = 0x00
    await settle()

    # Release the asynchronous reset while the clock is low.
    dut.rst.value = 0
    await settle()

    # The register is clear before any write is requested.
    observed = int(dut.rdata1.value)
    assert observed == 0x00000000, (
        f"x13 before write request: expected 0x00000000, observed 0x{observed:08X}"
    )

    # Request the write while the clock is still low.
    dut.we.value = 1
    dut.waddr.value = target
    dut.wdata.value = data
    await settle()

    # Commit with a single rising edge, then return the clock low.
    dut.clk.value = 1
    await settle()
    dut.clk.value = 0
    await settle()

    # Disable writing so the bypass cannot supply the value.
    dut.we.value = 0
    await settle()

    observed = int(dut.rdata1.value)
    assert observed == data, (
        f"x13 after committed write with we=0: expected 0x{data:08X}, "
        f"observed 0x{observed:08X}"
    )

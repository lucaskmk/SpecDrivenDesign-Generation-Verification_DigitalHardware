import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def x0_pending_write_is_not_bypassed(dut):
    """A pending nonzero write to x0 must not reach either read port."""
    # Initialize every input to a known value and clear state asynchronously.
    # The clock is held low for the whole test, so no rising edge occurs.
    dut.clk.value = 0
    dut.rst.value = 1
    dut.we.value = 0
    dut.waddr.value = 0x00
    dut.wdata.value = 0x00000000
    dut.raddr1.value = 0x00
    dut.raddr2.value = 0x00
    await Timer(1, unit="ns")

    dut.rst.value = 0
    await Timer(1, unit="ns")

    # Request a nonzero write to x0 while both read ports select x0.
    pending = 0x13579BDF
    dut.we.value = 1
    dut.waddr.value = 0x00
    dut.wdata.value = pending
    await Timer(1, unit="ns")

    observed1 = int(dut.rdata1.value)
    observed2 = int(dut.rdata2.value)
    assert observed1 == 0x00000000, (
        f"rdata1 with pending write of 0x{pending:08X} to x0: "
        f"expected 0x00000000, observed 0x{observed1:08X}"
    )
    assert observed2 == 0x00000000, (
        f"rdata2 with pending write of 0x{pending:08X} to x0: "
        f"expected 0x00000000, observed 0x{observed2:08X}"
    )

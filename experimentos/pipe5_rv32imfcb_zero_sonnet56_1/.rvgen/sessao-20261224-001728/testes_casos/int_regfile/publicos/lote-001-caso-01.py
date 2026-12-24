import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def reset_overrides_pending_bypass(dut):
    """Asserting reset forces a bypassing read port to zero."""
    pending_addr = 0x05
    pending_data = 0x13579BDF

    # Drive every input to a known value and apply an initial asynchronous reset.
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

    # Support condition: with reset deasserted, the pending write is bypassed.
    # The clock stays low, so the write is never committed.
    dut.we.value = 1
    dut.waddr.value = pending_addr
    dut.wdata.value = pending_data
    dut.raddr1.value = pending_addr
    await Timer(1, unit="ns")

    observed = int(dut.rdata1.value)
    assert observed == pending_data, (
        f"support bypass with rst=0: expected 0x{pending_data:08X}, "
        f"observed 0x{observed:08X}"
    )

    # Only reset changes. The write request and read address remain selected.
    dut.rst.value = 1
    await Timer(1, unit="ns")

    observed = int(dut.rdata1.value)
    assert observed == 0x00000000, (
        f"reset priority over bypass on rdata1: expected 0x00000000, "
        f"observed 0x{observed:08X}"
    )

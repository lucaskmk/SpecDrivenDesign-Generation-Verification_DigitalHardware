import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def deasserted_we_suppresses_write_through_bypass(dut):
    """With we=0, a read port matching waddr returns the stored value, not wdata."""
    target = 0x09
    pending = 0x13579BDF
    stored = 0x00000000

    # Known initial inputs; clk stays low for the whole test (no rising edge).
    dut.clk.value = 0
    dut.rst.value = 0
    dut.we.value = 0
    dut.waddr.value = 0x00
    dut.wdata.value = 0x00000000
    dut.raddr1.value = 0x00
    dut.raddr2.value = 0x00
    await Timer(1, unit="ns")

    # Support only: asynchronous reset gives a known zero stored value.
    dut.rst.value = 1
    await Timer(1, unit="ns")
    dut.rst.value = 0
    await Timer(1, unit="ns")

    # Matching nonzero address and differing data, write enable deasserted.
    dut.waddr.value = target
    dut.raddr1.value = target
    dut.wdata.value = pending
    dut.we.value = 0
    await Timer(1, unit="ns")

    observed = int(dut.rdata1.value)
    assert observed == stored, (
        f"rdata1 with we=0 and raddr1 == waddr == 0x{target:02X}: "
        f"expected stored value 0x{stored:08X}, observed 0x{observed:08X} "
        f"(presented wdata 0x{pending:08X})"
    )

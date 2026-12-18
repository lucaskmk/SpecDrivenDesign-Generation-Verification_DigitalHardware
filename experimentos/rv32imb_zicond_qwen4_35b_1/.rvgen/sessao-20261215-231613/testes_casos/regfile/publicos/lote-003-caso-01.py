import cocotb
from cocotb.clock import Clock
from cocotb.triggers import Timer, RisingEdge


@cocotb.test()
async def test_x0_write_discarded(dut):
    """
    Verify that a synchronous write commit targeting the zero register (x0)
    is discarded: with rst inactive, a write request with rd_write asserted
    and a nonzero data word at rd_addr = 0 leaves x0 unchanged, and a
    subsequent combinational read of address 0 returns 0x00000000.
    """
    # Start a single clock for the DUT.
    clock = Clock(dut.clk, 10, unit="ns")
    cocotb.start_soon(clock.start())

    # Drive every declared input port to a known value and assert reset.
    dut.rst.value = 1
    dut.rs1_addr.value = 0x00
    dut.rs2_addr.value = 0x00
    dut.rd_addr.value = 0x00
    dut.rd_write.value = 0
    dut.rd_data.value = 0x00000000

    # Let the asynchronous reset settle. The clock is running, but rst = 1
    # forces all read ports to zero combinationally.
    await Timer(20, unit="ns")

    # Deassert reset to enter normal operation.
    dut.rst.value = 0
    await Timer(5, unit="ns")

    # Synchronize to a rising edge to have a deterministic starting point
    # for the write request.
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    # Present a synchronous write request to the zero register with a
    # nonzero data word and write-enable asserted.
    dut.rd_addr.value = 0x00
    dut.rd_write.value = 1
    dut.rd_data.value = 0xFFFFFFFF

    # Commit the write request on the next rising edge of clk.
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    # Select the zero register on the first read port and observe
    # combinationally after the committing edge. The second read port is
    # also driven to a known address but is not part of the focal assertion.
    dut.rs1_addr.value = 0x00
    dut.rs2_addr.value = 0x00

    await Timer(1, unit="ns")

    # The write to x0 must be discarded: the read port returns zero even
    # though write-enable was asserted with a nonzero data word.
    assert int(dut.rs1_data.value) == 0x00000000, (
        "expected rs1_data = 0x00000000 after a discarded write to x0, "
        "observed 0x{:08X}".format(int(dut.rs1_data.value))
    )

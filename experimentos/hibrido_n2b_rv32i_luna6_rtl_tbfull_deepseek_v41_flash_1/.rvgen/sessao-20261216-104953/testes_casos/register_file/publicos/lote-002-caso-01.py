import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer


@cocotb.test()
async def test_rs2_data_async_selection(dut):
    """rs2_data asynchronously reflects the register selected by rs2_addr."""
    # Single clock for the DUT.
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    # Asynchronous active-high reset: assert, wait, deassert.
    dut.rst.value = 1
    dut.rs1_addr.value = 0x00
    dut.rs2_addr.value = 0x00
    dut.rd_addr.value = 0x00
    dut.rd_data.value = 0x00000000
    dut.rd_write.value = 0
    await Timer(1, unit="ns")
    dut.rst.value = 0
    await Timer(1, unit="ns")

    # Support path: commit a distinguishable value to a nonzero register (x1)
    # on a rising edge, and confirm it on port 1.
    value = 0xDEADBEEF
    dut.rd_addr.value = 0x01  # x1
    dut.rd_data.value = value
    dut.rd_write.value = 1
    dut.rs1_addr.value = 0x01  # x1
    dut.rs2_addr.value = 0x00  # x0

    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    assert int(dut.rs1_data.value) == value, (
        "expected rs1_data = 0x%08X after write to x1, observed 0x%08X"
        % (value, int(dut.rs1_data.value))
    )

    # Stop driving the write port; no further writes.
    dut.rd_write.value = 0

    # Focal behavior: change only rs2_addr to the written register and read
    # rs2_data asynchronously, without any clock edge.
    dut.rs2_addr.value = 0x01  # x1
    await Timer(1, unit="ns")
    assert int(dut.rs2_data.value) == value, (
        "expected rs2_data = 0x%08X when rs2_addr selects x1, observed 0x%08X"
        % (value, int(dut.rs2_data.value))
    )

    # Drive rs2_addr to x0 and observe rs2_data asynchronously.
    dut.rs2_addr.value = 0x00  # x0
    await Timer(1, unit="ns")
    assert int(dut.rs2_data.value) == 0x00000000, (
        "expected rs2_data = 0x00000000 when rs2_addr selects x0, observed 0x%08X"
        % int(dut.rs2_data.value)
    )

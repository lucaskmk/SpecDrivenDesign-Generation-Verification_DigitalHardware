import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer


@cocotb.test()
async def test_write_suppressed_when_rd_write_low(dut):
    """A write request with rd_write = '0' must not modify the selected register."""
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    # Initialize all inputs to known values and apply asynchronous reset.
    dut.rst.value = 1
    dut.rs1_addr.value = 0x01  # x1
    dut.rs2_addr.value = 0x01  # x1
    dut.rd_addr.value = 0x01   # x1
    dut.rd_data.value = 0x00000000
    dut.rd_write.value = 0

    await Timer(1, unit="ns")
    dut.rst.value = 0
    await Timer(1, unit="ns")

    # Support: establish a known value in x1 via an enabled write.
    dut.rd_addr.value = 0x01
    dut.rd_data.value = 0x12345678
    dut.rd_write.value = 1
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    # Confirm the enabled write took effect through an asynchronous read.
    dut.rs1_addr.value = 0x01
    await Timer(1, unit="ns")
    observed = int(dut.rs1_data.value)
    assert observed == 0x12345678, (
        "expected rs1_data = 0x12345678 after enabled write, observed 0x%08X"
        % observed
    )

    # Focal behavior: present a different rd_data with rd_write = '0' at a
    # synchronous write opportunity. The write must be suppressed.
    dut.rd_addr.value = 0x01
    dut.rd_data.value = 0xDEADBEEF
    dut.rd_write.value = 0
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    # Asynchronous read must still show the originally written value.
    dut.rs1_addr.value = 0x01
    await Timer(1, unit="ns")
    observed = int(dut.rs1_data.value)
    assert observed == 0x12345678, (
        "expected rs1_data = 0x12345678 after suppressed write, observed 0x%08X"
        % observed
    )

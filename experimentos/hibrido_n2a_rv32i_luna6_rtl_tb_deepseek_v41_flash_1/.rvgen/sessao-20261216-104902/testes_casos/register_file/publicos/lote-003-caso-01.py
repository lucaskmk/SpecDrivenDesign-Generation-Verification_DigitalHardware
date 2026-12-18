import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer


@cocotb.test()
async def test_async_read_selection_follows_address_change(dut):
    # Single clock for the DUT.
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    # Drive every input to a known value before any observation.
    dut.rs1_addr.value = 0x00
    dut.rs2_addr.value = 0x00
    dut.rd_addr.value = 0x00
    dut.rd_data.value = 0x00000000
    dut.rd_write.value = 0
    dut.rst.value = 0

    # Asynchronous reset establishes the zero baseline.
    dut.rst.value = 1
    await Timer(1, unit="ns")
    dut.rst.value = 0
    await Timer(1, unit="ns")

    # Support: enabled write to a representative nonzero register (x5).
    pattern = 0x12345678
    dut.rd_addr.value = 0x05
    dut.rd_data.value = pattern
    dut.rd_write.value = 1
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    # Stop driving a write; no further write should occur.
    dut.rd_write.value = 0
    dut.rd_addr.value = 0x00
    dut.rd_data.value = 0x00000000

    # Focal read port selects x0 first.
    dut.rs1_addr.value = 0x00
    await Timer(1, unit="ns")
    observed_zero = int(dut.rs1_data.value)
    assert observed_zero == 0x00000000, (
        "expected rs1_data=0x00000000 while rs1_addr selects x0, "
        f"observed 0x{observed_zero:08X}"
    )

    # Change only the focal read address, without an intervening clock edge.
    dut.rs1_addr.value = 0x05
    await Timer(1, unit="ns")
    observed_written = int(dut.rs1_data.value)
    assert observed_written == pattern, (
        f"expected rs1_data=0x{pattern:08X} after rs1_addr changes to x5 "
        f"without a clock edge, observed 0x{observed_written:08X}"
    )

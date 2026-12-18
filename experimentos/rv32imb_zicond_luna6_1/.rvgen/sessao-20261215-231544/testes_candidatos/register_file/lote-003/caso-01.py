import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer


@cocotb.test()
async def test_rd_write_low_suppresses_update(dut):
    dut.clk.value = 0
    dut.rst.value = 1
    dut.rs1_addr.value = 0x01
    dut.rs2_addr.value = 0x00
    dut.rd_addr.value = 0x01
    dut.rd_data.value = 0x13579BDF
    dut.rd_write.value = 0

    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    await Timer(1, unit="ns")
    dut.rst.value = 0

    # Establish and confirm the destination's original value.
    dut.rd_data.value = 0x13579BDF
    dut.rd_write.value = 1
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    observed = int(dut.rs1_data.value)
    assert observed == 0x13579BDF, (
        f"Expected enabled write to establish 0x13579BDF, observed 0x{observed:08X}"
    )

    # Present different data to the same destination with writes disabled.
    dut.rd_data.value = 0x2468ACE0
    dut.rd_write.value = 0
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    observed = int(dut.rs1_data.value)
    assert observed == 0x13579BDF, (
        f"Expected rd_write low to preserve 0x13579BDF, observed 0x{observed:08X}"
    )

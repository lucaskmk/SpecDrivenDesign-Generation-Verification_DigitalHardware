import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer


@cocotb.test()
async def test_rs2_zero_during_async_reset(dut):
    dut.clk.value = 0
    dut.rst.value = 1
    dut.rs1_addr.value = 0x00
    dut.rs2_addr.value = 0x05
    dut.rd_addr.value = 0x05
    dut.rd_write.value = 0
    dut.rd_data.value = 0xA5C37E19

    cocotb.start_soon(Clock(dut.clk, 20, unit="ns").start(start_high=False))
    await Timer(1, unit="ns")

    dut.rst.value = 0
    dut.rd_write.value = 1
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    dut.rd_write.value = 0

    observed = int(dut.rs2_data.value)
    assert observed == 0xA5C37E19, (
        f"Expected 0xA5C37E19 before reset, observed 0x{observed:08X}"
    )

    # The clock remains high until after this reset check.
    dut.rst.value = 1
    await Timer(1, unit="ns")

    observed = int(dut.rs2_data.value)
    assert observed == 0x00000000, (
        f"Expected 0x00000000 during reset, observed 0x{observed:08X}"
    )

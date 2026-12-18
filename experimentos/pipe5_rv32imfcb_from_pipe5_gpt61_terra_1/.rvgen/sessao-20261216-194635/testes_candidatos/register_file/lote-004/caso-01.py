import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer


@cocotb.test()
async def test_async_reset_clears_populated_register(dut):
    dut.clk.value = 0
    dut.rst.value = 1
    dut.rs1_index.value = 0x0F
    dut.rs2_index.value = 0x00
    dut.rd_index.value = 0x0F
    dut.write_enable.value = 0
    dut.write_data.value = 0xA5C35A7E

    cocotb.start_soon(Clock(dut.clk, 20, unit="ns").start(start_high=False))

    await Timer(1, unit="ns")
    dut.rst.value = 0
    dut.write_enable.value = 1

    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    dut.write_enable.value = 0

    observed = int(dut.rs1_data.value)
    assert observed == 0xA5C35A7E, (
        f"Expected 0xA5C35A7E before reset, observed 0x{observed:08X}"
    )

    dut.rst.value = 1
    await Timer(1, unit="ns")
    observed = int(dut.rs1_data.value)
    assert observed == 0x00000000, (
        f"Expected 0x00000000 during reset, observed 0x{observed:08X}"
    )

    dut.rst.value = 0
    await Timer(1, unit="ns")
    observed = int(dut.rs1_data.value)
    assert observed == 0x00000000, (
        f"Expected 0x00000000 after reset, observed 0x{observed:08X}"
    )

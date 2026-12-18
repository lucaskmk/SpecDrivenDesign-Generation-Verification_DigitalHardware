import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer


@cocotb.test()
async def test_enabled_write_to_nonzero_register(dut):
    dut.clk.value = 0
    dut.rst.value = 1
    dut.rs1_index.value = 0x0F
    dut.rs2_index.value = 0x00
    dut.rd_index.value = 0x0F
    dut.write_enable.value = 0
    dut.write_data.value = 0x00000000

    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start(start_high=False))
    await Timer(1, unit="ns")

    dut.rst.value = 0
    dut.write_enable.value = 1
    dut.write_data.value = 0xA53CC3F0

    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    dut.write_enable.value = 0

    observed = int(dut.rs1_data.value)
    assert observed == 0xA53CC3F0, (
        f"Expected 0xA53CC3F0, observed 0x{observed:08X}"
    )

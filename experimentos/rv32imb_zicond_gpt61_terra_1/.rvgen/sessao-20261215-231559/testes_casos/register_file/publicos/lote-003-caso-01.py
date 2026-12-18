import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer


@cocotb.test()
async def test_rs2_reads_written_value(dut):
    dut.clk.value = 0
    dut.rst.value = 1
    dut.rs1_index.value = 0x0F
    dut.rs2_index.value = 0x0F
    dut.rd_index.value = 0x0F
    dut.write_enable.value = 0
    dut.write_data.value = 0x00000000

    cocotb.start_soon(Clock(dut.clk, 100, unit="ns").start(start_high=False))
    await Timer(1, unit="ns")

    dut.rst.value = 0
    dut.write_data.value = 0xA5C39E71
    dut.write_enable.value = 1
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    dut.write_enable.value = 0

    rs1_observed = int(dut.rs1_data.value)
    assert rs1_observed == 0xA5C39E71, (
        f"Expected rs1_data 0xA5C39E71, observed 0x{rs1_observed:08X}"
    )

    rs2_observed = int(dut.rs2_data.value)
    assert rs2_observed == 0xA5C39E71, (
        f"Expected rs2_data 0xA5C39E71, observed 0x{rs2_observed:08X}"
    )

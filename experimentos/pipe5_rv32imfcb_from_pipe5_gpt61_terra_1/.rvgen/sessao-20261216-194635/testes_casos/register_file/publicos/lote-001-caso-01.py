import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer


@cocotb.test()
async def test_enabled_write_to_x0_is_ignored(dut):
    dut.clk.value = 0
    dut.rst.value = 1
    dut.rs1_index.value = 0x00
    dut.rs2_index.value = 0x00
    dut.rd_index.value = 0x00
    dut.write_enable.value = 0
    dut.write_data.value = 0x00000000

    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start(start_high=False))
    await Timer(1, unit="ns")

    dut.rst.value = 0
    dut.write_enable.value = 1
    dut.write_data.value = 0xA5A55A5A

    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    observed_rs1 = int(dut.rs1_data.value)
    observed_rs2 = int(dut.rs2_data.value)
    assert observed_rs1 == 0x00000000, (
        f"rs1: expected 0x00000000, observed 0x{observed_rs1:08X}"
    )
    assert observed_rs2 == 0x00000000, (
        f"rs2: expected 0x00000000, observed 0x{observed_rs2:08X}"
    )

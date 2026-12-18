import cocotb
from cocotb.clock import Clock
from cocotb.triggers import Timer


@cocotb.test()
async def test_rs1_x0_during_normal_operation(dut):
    dut.clk.value = 0
    dut.rst.value = 1
    dut.rs1_index.value = 0x01
    dut.rs2_index.value = 0x00
    dut.rd_index.value = 0x00
    dut.write_enable.value = 0
    dut.write_data.value = 0x00000000

    cocotb.start_soon(Clock(dut.clk, 100, unit="ns").start(start_high=False))
    await Timer(1, unit="ns")

    dut.rst.value = 0
    dut.rs1_index.value = 0x00
    await Timer(1, unit="ns")

    observed = int(dut.rs1_data.value)
    assert observed == 0x00000000, (
        f"Expected rs1_data 0x00000000 for x0, observed 0x{observed:08X}"
    )

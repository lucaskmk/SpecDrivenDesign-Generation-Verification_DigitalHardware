import cocotb
from cocotb.triggers import Timer

@cocotb.test()
async def test_reset(dut):
    dut.clk.value = 0
    dut.rst.value = 1
    dut.rs1.value = 0
    dut.rs2.value = 0
    dut.rd.value = 0
    dut.write_enable.value = 0
    dut.write_data.value = 0
    await Timer(1, unit="ns")
    assert int(dut.read_data1.value) == 0

import cocotb
from cocotb.triggers import Timer

@cocotb.test()
async def test_reset_forces_reads_zero_independent_of_indices(dut):
    dut.clk.value = 0
    dut.rst.value = 0
    dut.rs1.value = 0x00
    dut.rs2.value = 0x00
    dut.rd.value = 0x00
    dut.write_enable.value = 0
    dut.write_data.value = 0x00000000
    await Timer(1, unit="ns")

    dut.rst.value = 1
    dut.rs1.value = 0x01
    dut.rs2.value = 0x1F
    dut.write_enable.value = 0
    await Timer(1, unit="ns")

    assert int(dut.read_data1.value) == 0x00000000
    assert int(dut.read_data2.value) == 0x00000000

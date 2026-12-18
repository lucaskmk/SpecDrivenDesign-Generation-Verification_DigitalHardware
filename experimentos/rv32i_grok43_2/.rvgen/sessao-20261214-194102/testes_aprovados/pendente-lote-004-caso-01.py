import cocotb
from cocotb.triggers import RisingEdge, Timer
from cocotb.clock import Clock

@cocotb.test()
async def test_index0_write_suppression(dut):
    cocotb.start_soon(Clock(dut.clk, 10, units="ns").start())
    dut.rst.value = 0
    dut.rs1.value = 0
    dut.rs2.value = 0
    dut.rd.value = 0
    dut.write_enable.value = 0
    dut.write_data.value = 0
    await Timer(1, unit="ns")

    dut.rst.value = 1
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    dut.rst.value = 0
    await Timer(1, unit="ns")

    dut.rs1.value = 0
    dut.rs2.value = 1
    dut.rd.value = 1
    dut.write_enable.value = 1
    dut.write_data.value = 0xAAAAAAAA
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    dut.rd.value = 0
    dut.write_enable.value = 1
    dut.write_data.value = 0x12345678
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    dut.write_enable.value = 0
    dut.rs1.value = 0
    dut.rs2.value = 1
    await Timer(1, unit="ns")
    assert int(dut.read_data1.value) == 0x00000000
    assert int(dut.read_data2.value) == 0xAAAAAAAA

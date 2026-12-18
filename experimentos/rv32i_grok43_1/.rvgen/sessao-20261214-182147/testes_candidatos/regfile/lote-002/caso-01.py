import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer

@cocotb.test()
async def test_x0_write_ignored(dut):
    Clock(dut.clk, 10, units="ns").start()
    dut.rst.value = 1
    dut.rs1.value = 0x00
    dut.rs2.value = 0x00
    dut.rd.value = 0x00
    dut.write_data.value = 0x00000000
    dut.reg_write.value = 0
    await Timer(1, units="ns")
    assert int(dut.read_data1.value) == 0x00000000
    assert int(dut.read_data2.value) == 0x00000000
    dut.rst.value = 0
    await RisingEdge(dut.clk)
    await Timer(1, units="ns")
    dut.rs1.value = 0x00
    dut.rs2.value = 0x00
    await Timer(1, units="ns")
    assert int(dut.read_data1.value) == 0x00000000
    assert int(dut.read_data2.value) == 0x00000000
    dut.rd.value = 0x00
    dut.write_data.value = 0xDEADBEEF
    dut.reg_write.value = 1
    await RisingEdge(dut.clk)
    await Timer(1, units="ns")
    dut.rs1.value = 0x00
    dut.rs2.value = 0x00
    await Timer(1, units="ns")
    assert int(dut.read_data1.value) == 0x00000000
    assert int(dut.read_data2.value) == 0x00000000

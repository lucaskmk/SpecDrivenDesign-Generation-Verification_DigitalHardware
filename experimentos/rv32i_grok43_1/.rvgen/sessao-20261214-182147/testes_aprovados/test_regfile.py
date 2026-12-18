import cocotb
from cocotb.clock import Clock
from cocotb.triggers import Timer

@cocotb.test()
async def test_rst_override(dut):
    Clock(dut.clk, 10, units="ns").start()
    dut.rst.value = 1
    dut.rs1.value = 0x1F
    dut.rs2.value = 0x0A
    dut.rd.value = 0x05
    dut.write_data.value = 0xDEADBEEF
    dut.reg_write.value = 1
    await Timer(1, units="ns")
    assert int(dut.read_data1.value) == 0 and int(dut.read_data2.value) == 0

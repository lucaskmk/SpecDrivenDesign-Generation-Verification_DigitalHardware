import cocotb
from cocotb.clock import Clock
from cocotb.triggers import Timer

@cocotb.test()
async def test_x0_read_zero(dut):
    Clock(dut.clk, 10, units="ns").start()
    dut.rst.value = 1
    dut.rs1.value = 0x00
    dut.rs2.value = 0x00
    dut.rd.value = 0x00
    dut.write_data.value = 0x00000000
    dut.reg_write.value = 0
    await Timer(1, units="ns")
    dut.rst.value = 0
    await Timer(1, units="ns")
    assert int(dut.read_data1.value) == 0x00000000, f"expected 0x00000000 got {int(dut.read_data1.value):08X}"
    assert int(dut.read_data2.value) == 0x00000000, f"expected 0x00000000 got {int(dut.read_data2.value):08X}"

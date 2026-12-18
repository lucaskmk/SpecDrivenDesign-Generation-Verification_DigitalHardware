import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer

@cocotb.test()
async def test_reg_write_disable(dut):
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

    # Prerequisite: nonzero write to non-x0 register observed via rs1
    dut.rd.value = 0x02
    dut.write_data.value = 0x12345678
    dut.reg_write.value = 1
    await RisingEdge(dut.clk)
    await Timer(1, units="ns")
    dut.rs1.value = 0x02
    await Timer(1, units="ns")
    assert int(dut.read_data1.value) == 0x12345678, \
        f"expected 0x12345678 observed {hex(int(dut.read_data1.value))}"

    # New factor: reg_write asserted low, attempt different pattern
    dut.rd.value = 0x02
    dut.write_data.value = 0x87654321
    dut.reg_write.value = 0
    await RisingEdge(dut.clk)
    await Timer(1, units="ns")
    dut.rs1.value = 0x02
    await Timer(1, units="ns")
    assert int(dut.read_data1.value) == 0x12345678, \
        f"expected 0x12345678 observed {hex(int(dut.read_data1.value))}"

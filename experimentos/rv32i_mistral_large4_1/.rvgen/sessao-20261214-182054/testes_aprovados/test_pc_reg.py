import cocotb
from cocotb.triggers import Timer

@cocotb.test()
async def test_pc_reg_async_reset(dut):
    dut.clk.value = 0
    dut.rst.value = 1
    dut.next_pc.value = 0xDEADBEEF
    await Timer(1, units="ns")
    assert int(dut.pc.value) == 0x00000000, f"expected 0x00000000, got {hex(int(dut.pc.value))}"

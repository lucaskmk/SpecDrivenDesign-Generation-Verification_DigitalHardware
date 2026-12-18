import cocotb
from cocotb.triggers import Timer

@cocotb.test()
async def test_alu_logic_and(dut):
    dut.op.value = 0x9
    dut.a.value = 0x0000000F
    dut.b.value = 0x00000003
    await Timer(1, unit="ns")
    assert int(dut.result.value) == 0x00000003
    assert int(dut.zero.value) == 0

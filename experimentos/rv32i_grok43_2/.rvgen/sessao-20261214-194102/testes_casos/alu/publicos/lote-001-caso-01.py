import cocotb
from cocotb.triggers import Timer

@cocotb.test()
async def test_alu_zero_result_predicate(dut):
    dut.op.value = 0x0
    dut.a.value = 0x00000001
    dut.b.value = 0xFFFFFFFF
    await Timer(1, unit="ns")
    assert int(dut.result.value) == 0x00000000
    assert int(dut.zero.value) == 1

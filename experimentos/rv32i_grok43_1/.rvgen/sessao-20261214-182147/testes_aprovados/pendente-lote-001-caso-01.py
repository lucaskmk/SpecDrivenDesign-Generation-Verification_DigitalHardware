import cocotb
from cocotb.triggers import Timer

@cocotb.test()
async def test_alu_zero_flag_add(dut):
    # Drive inputs for ADD producing result == 0
    dut.a.value = 0x00000001
    dut.b.value = 0xFFFFFFFF
    dut.alu_op.value = 0x0
    await Timer(1, unit="ns")
    assert int(dut.result.value) == 0x00000000
    assert int(dut.zero.value) == 1
    assert int(dut.less.value) == 0
    assert int(dut.lessu.value) == 1

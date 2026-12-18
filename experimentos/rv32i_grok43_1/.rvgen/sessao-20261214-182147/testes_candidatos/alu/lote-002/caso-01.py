import cocotb
from cocotb.triggers import Timer

@cocotb.test()
async def test_alu_sub_zero(dut):
    # SUB zero result, sign bit of b = 0
    dut.a.value = 0x00000005
    dut.b.value = 0x00000005
    dut.alu_op.value = 0x1
    await Timer(1, unit="ns")
    assert int(dut.result.value) == 0x00000000
    assert int(dut.zero.value) == 1
    assert int(dut.less.value) == 0
    assert int(dut.lessu.value) == 0

    # SUB zero result, sign bit of b = 1
    dut.a.value = 0x80000000
    dut.b.value = 0x80000000
    dut.alu_op.value = 0x1
    await Timer(1, unit="ns")
    assert int(dut.result.value) == 0x00000000
    assert int(dut.zero.value) == 1
    assert int(dut.less.value) == 0
    assert int(dut.lessu.value) == 0

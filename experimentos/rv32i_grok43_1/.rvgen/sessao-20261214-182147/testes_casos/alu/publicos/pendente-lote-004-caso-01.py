import cocotb
from cocotb.triggers import Timer

@cocotb.test()
async def test_alu_or(dut):
    # zero-result pair
    dut.a.value = 0x00000000
    dut.b.value = 0x00000000
    dut.alu_op.value = 0x3
    await Timer(1, unit="ns")
    assert int(dut.result.value) == 0x00000000
    assert int(dut.zero.value) == 1
    assert int(dut.less.value) == 0
    assert int(dut.lessu.value) == 0

    # differ only in bit 0
    dut.a.value = 0x00000000
    dut.b.value = 0x00000001
    dut.alu_op.value = 0x3
    await Timer(1, unit="ns")
    assert int(dut.result.value) == 0x00000001
    assert int(dut.zero.value) == 0
    assert int(dut.less.value) == 1
    assert int(dut.lessu.value) == 1

    # differ only in bit 15
    dut.a.value = 0x00000000
    dut.b.value = 0x00008000
    dut.alu_op.value = 0x3
    await Timer(1, unit="ns")
    assert int(dut.result.value) == 0x00008000
    assert int(dut.zero.value) == 0
    assert int(dut.less.value) == 1
    assert int(dut.lessu.value) == 1

    # differ only in bit 31
    dut.a.value = 0x00000000
    dut.b.value = 0x80000000
    dut.alu_op.value = 0x3
    await Timer(1, unit="ns")
    assert int(dut.result.value) == 0x80000000
    assert int(dut.zero.value) == 0
    assert int(dut.less.value) == 0
    assert int(dut.lessu.value) == 1

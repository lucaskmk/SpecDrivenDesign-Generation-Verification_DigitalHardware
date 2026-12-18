import cocotb
from cocotb.triggers import Timer

@cocotb.test()
async def test_alu_sub_borrow_nonzero(dut):
    dut.op.value = 0x1
    dut.a.value = 0x00000001
    dut.b.value = 0x00000002
    await Timer(1, unit="ns")
    assert int(dut.result.value) == 0xFFFFFFFF
    assert int(dut.zero.value) == 0

import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def smoke_test_add(dut):
    dut.a.value = 0x00000012
    dut.b.value = 0x00000003
    dut.alu_op.value = 0x0
    await Timer(1, unit="ns")
    assert int(dut.result.value) == 0x00000015, "Expected result 0x00000015"

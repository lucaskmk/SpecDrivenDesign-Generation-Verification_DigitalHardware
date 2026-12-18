import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_alu_or(dut):
    # Stimulus: OR of two non-zero values producing non-zero result
    # distinguishable from AND (0x00000001) and XOR (0x00000006)
    dut.op.value = 0x8
    dut.a.value = 0x00000005
    dut.b.value = 0x00000003
    await Timer(1, unit="ns")
    assert int(dut.result.value) == 0x00000007
    assert int(dut.zero.value) == 0

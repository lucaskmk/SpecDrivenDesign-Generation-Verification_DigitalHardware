import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_lui_result(dut):
    dut.valid.value = 1
    dut.instr.value = 0x00000037
    dut.pc.value = 0x00000100
    dut.immediate.value = 0x12345000
    dut.operand1.value = 0x11111111
    dut.operand2.value = 0x22222222

    await Timer(1, unit="ns")

    observed = int(dut.result.value)
    assert observed == 0x12345000, (
        f"Expected result 0x12345000, observed 0x{observed:08X}"
    )

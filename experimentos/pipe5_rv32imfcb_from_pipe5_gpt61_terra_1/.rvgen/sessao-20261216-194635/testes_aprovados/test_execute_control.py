import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_lui_result(dut):
    dut.valid.value = 1
    dut.instr.value = 0x00000037
    dut.pc.value = 0x00000000
    dut.sequential_pc.value = 0x00000004
    dut.immediate.value = 0x12345000
    dut.operand1.value = 0x00000000
    dut.operand2.value = 0x00000000

    await Timer(1, unit="ns")

    observed = int(dut.result.value)
    assert observed == 0x12345000, (
        f"Expected result 0x12345000, observed 0x{observed:08X}"
    )

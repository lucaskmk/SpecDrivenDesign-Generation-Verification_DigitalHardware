import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def sub_result(dut):
    dut.operand_a.value = 0x96A53CC3
    dut.operand_b.value = 0x1357E024
    dut.alu_op.value = 0x1

    await Timer(1, unit="ns")

    expected = (0x96A53CC3 - 0x1357E024) & 0xFFFFFFFF
    observed = int(dut.result.value)
    assert observed == expected, (
        f"SUB result: expected 0x{expected:08X}, observed 0x{observed:08X}"
    )

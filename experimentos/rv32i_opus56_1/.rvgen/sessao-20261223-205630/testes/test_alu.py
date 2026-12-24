import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_alu_add_smoke(dut):
    """ADD: result follows operand_a + operand_b combinationally."""
    operand_a = 0xF0000F0C
    operand_b = 0x000000A4
    alu_op = 0x0
    expected = 0xF0000FB0

    dut.operand_a.value = operand_a
    dut.operand_b.value = operand_b
    dut.alu_op.value = alu_op
    await Timer(1, unit="ns")

    observed = int(dut.result.value)
    assert observed == expected, (
        f"ADD alu_op=0x{alu_op:X} operand_a=0x{operand_a:08X} "
        f"operand_b=0x{operand_b:08X}: expected 0x{expected:08X}, "
        f"observed 0x{observed:08X}"
    )

import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_alu_and_all_bit_pairs(dut):
    """Verify combinational bitwise AND across all four input bit-pair combinations."""
    operand_a = 0xF0F000FF
    operand_b = 0x00FF000F
    alu_op_and = 0x09

    dut.a.value = operand_a
    dut.b.value = operand_b
    dut.alu_op.value = alu_op_and

    await Timer(1, unit="ns")

    observed = int(dut.result.value)
    expected = operand_a & operand_b
    mod_add = (operand_a + operand_b) & 0xFFFFFFFF
    mod_sub = (operand_a - operand_b) & 0xFFFFFFFF

    assert observed == expected, (
        f"AND mismatch for a=0x{operand_a:08X}, b=0x{operand_b:08X}, "
        f"alu_op=0x{alu_op_and:02X}: expected 0x{expected:08X}, got 0x{observed:08X}"
    )
    assert observed != operand_a, (
        f"AND output 0x{observed:08X} is not distinguishable from operand a 0x{operand_a:08X}"
    )
    assert observed != operand_b, (
        f"AND output 0x{observed:08X} is not distinguishable from operand b 0x{operand_b:08X}"
    )
    assert observed != mod_add, (
        f"AND output 0x{observed:08X} is not distinguishable from ADD 0x{mod_add:08X}"
    )
    assert observed != mod_sub, (
        f"AND output 0x{observed:08X} is not distinguishable from SUB 0x{mod_sub:08X}"
    )

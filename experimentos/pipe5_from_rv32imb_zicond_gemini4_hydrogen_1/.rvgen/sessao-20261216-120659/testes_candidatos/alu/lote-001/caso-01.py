import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_alu_add_wraparound(dut):
    """Verify 32-bit modular ADD wrap-around discards carry beyond bit 31."""
    alu_op_add = 0x0
    operand_a = 0x80000003
    operand_b = 0x90000010
    expected = (operand_a + operand_b) & 0xFFFFFFFF

    dut.alu_op.value = alu_op_add
    dut.a.value = operand_a
    dut.b.value = operand_b

    await Timer(1, unit="ns")

    observed = int(dut.result.value)
    assert observed == expected, (
        f"ADD wrap-around mismatch for a=0x{operand_a:08X}, b=0x{operand_b:08X}, "
        f"alu_op=0x{alu_op_add:02X}: expected 0x{expected:08X}, got 0x{observed:08X}"
    )

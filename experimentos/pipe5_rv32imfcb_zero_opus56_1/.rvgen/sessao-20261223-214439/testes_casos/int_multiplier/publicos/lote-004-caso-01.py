import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_mulhsu_binds_signed_role_to_op_a(dut):
    """MULHSU treats op_a as signed and op_b as unsigned (edge case E12)."""
    funct3 = 0x2
    op_a = 0xFFFFFFFD
    op_b = 0x00000007
    # Signed op_a: -3 * 7 = -21, so the high half is sign-filled.
    expected = 0xFFFFFFFF
    # High half produced if op_a were unsigned and op_b were signed.
    exchanged_roles = 0x00000006

    dut.funct3.value = funct3
    dut.op_a.value = op_a
    dut.op_b.value = op_b
    await Timer(1, unit="ns")

    actual = int(dut.result.value)
    assert actual == expected, (
        f"MULHSU funct3=0x{funct3:X} op_a=0x{op_a:08X} op_b=0x{op_b:08X}: "
        f"expected result=0x{expected:08X}, got 0x{actual:08X} "
        f"(exchanged operand roles would give 0x{exchanged_roles:08X})"
    )

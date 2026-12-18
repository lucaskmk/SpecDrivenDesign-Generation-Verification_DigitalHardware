import cocotb
from cocotb.triggers import Timer


MASK32 = 0xFFFFFFFF

# Private alu_op selector for OR (see the alu Operations table).
ALU_OP_OR = 0x8

# Non-zero operands with mixed bit overlap. Bytes 3 and 2 of the OR result are
# fully set, byte 1 mixes shared and one-sided bits, and byte 0 is one-sided.
OPERAND_A = 0xB2C4D6E8
OPERAND_B = 0x4D3B0F1C


async def settle_and_read(dut, a_val, b_val, op_val):
    """Drive all inputs of alu, take the 1 ns settle check point, return result."""
    dut.a.value = a_val & MASK32
    dut.b.value = b_val & MASK32
    dut.alu_op.value = op_val & 0xF
    await Timer(1, unit="ns")
    try:
        return int(dut.result.value)
    except ValueError as exc:
        raise AssertionError(
            f"result contains non-0/1 bits for a=0x{a_val & MASK32:08X}, "
            f"b=0x{b_val & MASK32:08X}, alu_op=0x{op_val & 0xF:X}: {exc}"
        ) from exc


@cocotb.test()
async def test_alu_or_mixed_overlap(dut):
    a = OPERAND_A
    b = OPERAND_B

    # Reference values computed from the operand definitions.
    expected_or = (a | b) & MASK32          # 0xFFFFDFFC
    expected_xor = (a ^ b) & MASK32         # 0xFFFFD9F4
    expected_add = (a + b) & MASK32         # 0xFFFFE604

    # Sanity of the test vector itself: the OR expectation must be distinct
    # from each operand, from XOR, and from ADD, so a pass-through or another
    # selected operation cannot satisfy the check.
    distinct = {expected_or, a, b, expected_xor, expected_add}
    assert len(distinct) == 5, (
        f"OR vector is not discriminating: OR=0x{expected_or:08X}, "
        f"XOR=0x{expected_xor:08X}, ADD=0x{expected_add:08X}, "
        f"a=0x{a:08X}, b=0x{b:08X}"
    )
    assert expected_or == 0xFFFFDFFC, (
        f"reference OR expected 0xFFFFDFFC, computed 0x{expected_or:08X}"
    )

    # Drive OR selection with the mixed-overlap operands, settle, and sample.
    got = await settle_and_read(dut, a, b, ALU_OP_OR)
    assert got == expected_or, (
        f"OR of a=0x{a:08X} and b=0x{b:08X} expected 0x{expected_or:08X}, "
        f"observed 0x{got:08X}"
    )

    # The observed value must not be XOR, ADD, or a pass-through of either operand.
    assert got != expected_xor, (
        f"OR result 0x{got:08X} equals XOR 0x{expected_xor:08X}"
    )
    assert got != expected_add, (
        f"OR result 0x{got:08X} equals ADD 0x{expected_add:08X}"
    )
    assert got != a, f"OR result 0x{got:08X} equals pass-through of a 0x{a:08X}"
    assert got != b, f"OR result 0x{got:08X} equals pass-through of b 0x{b:08X}"

import cocotb
from cocotb.triggers import Timer


async def _drive_and_check(dut, alu_op, op_name, a_val, b_val, expected):
    dut.a.value = a_val
    dut.b.value = b_val
    dut.alu_op.value = alu_op
    await Timer(1, unit="ns")

    observed = int(dut.result.value)
    assert observed == expected, (
        f"{op_name} mismatch for a=0x{a_val:08X}, b=0x{b_val:08X}: "
        f"expected 0x{expected:08X}, got 0x{observed:08X}"
    )


@cocotb.test()
async def test_alu_shift_amount_boundaries(dut):
    """Verify SLL, SRL, and SRA at extreme 5-bit shift counts (0x00000000 and 0x0000001F)."""
    op_sll = 0x1
    op_srl = 0x5
    op_sra = 0xD

    shamt_zero = 0x00000000
    shamt_max = 0x0000001F

    # Non-negative operand with LSB=1 (0x5AA51235) and negative operand with LSB=0 (0xA55A8764)
    a_nonneg = 0x5AA51235
    a_neg = 0xA55A8764

    test_vectors = [
        # Shift amount = 0: result equals operand a unmodified
        (op_sll, "SLL", a_nonneg, shamt_zero, a_nonneg),
        (op_srl, "SRL", a_nonneg, shamt_zero, a_nonneg),
        (op_sra, "SRA", a_nonneg, shamt_zero, a_nonneg),
        (op_sll, "SLL", a_neg, shamt_zero, a_neg),
        (op_srl, "SRL", a_neg, shamt_zero, a_neg),
        (op_sra, "SRA", a_neg, shamt_zero, a_neg),
        # Shift amount = 31 (0x0000001F): full-width displacement and sign/zero fill
        (op_sll, "SLL", a_nonneg, shamt_max, 0x80000000),
        (op_srl, "SRL", a_nonneg, shamt_max, 0x00000000),
        (op_sra, "SRA", a_nonneg, shamt_max, 0x00000000),
        (op_sll, "SLL", a_neg, shamt_max, 0x00000000),
        (op_srl, "SRL", a_neg, shamt_max, 0x00000001),
        (op_sra, "SRA", a_neg, shamt_max, 0xFFFFFFFF),
    ]

    for alu_op, op_name, a_val, b_val, expected in test_vectors:
        await _drive_and_check(dut, alu_op, op_name, a_val, b_val, expected)

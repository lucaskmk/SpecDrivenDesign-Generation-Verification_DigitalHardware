import cocotb
from cocotb.triggers import Timer


ALU_OP_SLT = 0x2
ALU_OP_SLTU = 0x3


async def _drive_and_check_cmp(dut, a_val, b_val, alu_op, op_name, expected):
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
async def test_alu_comparison_boundaries(dut):
    """Verify SLT and SLTU strict inequality at equal-operand and sign-bit boundaries."""
    # Equal operands must evaluate to 0x00000000 under both signed and unsigned modes.
    equal_operands = (
        0x00000000,
        0x7FFFFFFF,
        0x80000000,
        0xFFFFFFFF,
    )
    for val in equal_operands:
        await _drive_and_check_cmp(dut, val, val, ALU_OP_SLT, "SLT", 0x00000000)
        await _drive_and_check_cmp(dut, val, val, ALU_OP_SLTU, "SLTU", 0x00000000)

    # Hold b at the sign-bit boundary (0x80000000) and step a across 0x7FFFFFFF..0x80000001.
    b_boundary_cases = (
        (0x7FFFFFFF, 0x80000000, 0x00000000, 0x00000001),
        (0x80000000, 0x80000000, 0x00000000, 0x00000000),
        (0x80000001, 0x80000000, 0x00000000, 0x00000000),
    )
    for a_val, b_val, exp_slt, exp_sltu in b_boundary_cases:
        await _drive_and_check_cmp(dut, a_val, b_val, ALU_OP_SLT, "SLT", exp_slt)
        await _drive_and_check_cmp(dut, a_val, b_val, ALU_OP_SLTU, "SLTU", exp_sltu)

    # Hold a at the sign-bit boundary (0x80000000) and step b across 0x7FFFFFFF..0x80000001.
    a_boundary_cases = (
        (0x80000000, 0x7FFFFFFF, 0x00000001, 0x00000000),
        (0x80000000, 0x80000000, 0x00000000, 0x00000000),
        (0x80000000, 0x80000001, 0x00000001, 0x00000001),
    )
    for a_val, b_val, exp_slt, exp_sltu in a_boundary_cases:
        await _drive_and_check_cmp(dut, a_val, b_val, ALU_OP_SLT, "SLT", exp_slt)
        await _drive_and_check_cmp(dut, a_val, b_val, ALU_OP_SLTU, "SLTU", exp_sltu)

    # All-ones (0xFFFFFFFF) versus zero (0x00000000) flips outcome between signed and unsigned.
    await _drive_and_check_cmp(dut, 0xFFFFFFFF, 0x00000000, ALU_OP_SLT, "SLT", 0x00000001)
    await _drive_and_check_cmp(dut, 0xFFFFFFFF, 0x00000000, ALU_OP_SLTU, "SLTU", 0x00000000)
    await _drive_and_check_cmp(dut, 0x00000000, 0xFFFFFFFF, ALU_OP_SLT, "SLT", 0x00000000)
    await _drive_and_check_cmp(dut, 0x00000000, 0xFFFFFFFF, ALU_OP_SLTU, "SLTU", 0x00000001)

import cocotb
from cocotb.triggers import Timer

ALU_OP_SLT = 0x2
ALU_OP_SLTU = 0x3


async def _check_comparison(dut, op_name, alu_op, op_a, op_b, expected, case_label):
    dut.op_a.value = op_a
    dut.op_b.value = op_b
    dut.alu_op.value = alu_op
    await Timer(1, unit="ns")

    observed = int(dut.result.value)
    assert (observed & 0xFFFFFFFE) == 0x00000000, (
        f"{op_name} ({case_label}, alu_op=0x{alu_op:X}, "
        f"op_a=0x{op_a:08X}, op_b=0x{op_b:08X}): "
        f"upper bits must be 0x00000000, got result=0x{observed:08X}"
    )
    assert observed == expected, (
        f"{op_name} ({case_label}, alu_op=0x{alu_op:X}, "
        f"op_a=0x{op_a:08X}, op_b=0x{op_b:08X}): "
        f"expected 0x{expected:08X}, got 0x{observed:08X}"
    )


@cocotb.test()
async def test_alu_slt_sltu_same_sign_and_equal_boundaries(dut):
    """Verify SLT and SLTU strict less-than ordering within same-sign quadrants and at equality boundaries."""
    # Initialize all public inputs to known values before observation.
    dut.op_a.value = 0x00000000
    dut.op_b.value = 0x00000000
    dut.alu_op.value = ALU_OP_SLT
    await Timer(1, unit="ns")

    # (op_a, op_b, expected, description)
    # Within the same sign quadrant or for equal operands, SLT and SLTU share
    # identical strict less-than outcomes.
    test_cases = [
        # Non-negative same-sign quadrant: forward (<) and swapped (>)
        (0x00000005, 0x00000006, 0x00000001, "non-negative nominal op_a < op_b"),
        (0x00000006, 0x00000005, 0x00000000, "non-negative nominal op_a > op_b"),
        (0x00000000, 0x7FFFFFFF, 0x00000001, "non-negative extreme zero < max_signed_pos"),
        (0x7FFFFFFF, 0x00000000, 0x00000000, "non-negative extreme max_signed_pos > zero"),
        # Negative same-sign quadrant: forward (<) and swapped (>)
        (0x80000000, 0x80000001, 0x00000001, "negative min_signed_neg < min_signed_neg+1"),
        (0x80000001, 0x80000000, 0x00000000, "negative min_signed_neg+1 > min_signed_neg"),
        (0xFFFFFFFE, 0xFFFFFFFF, 0x00000001, "negative max_unsigned-1 < max_unsigned"),
        (0xFFFFFFFF, 0xFFFFFFFE, 0x00000000, "negative max_unsigned > max_unsigned-1"),
        (0x80000000, 0xFFFFFFFF, 0x00000001, "negative extreme min_signed_neg < max_unsigned"),
        (0xFFFFFFFF, 0x80000000, 0x00000000, "negative extreme max_unsigned > min_signed_neg"),
        # Equal operand boundaries across zero, signed extremes, and unsigned max
        (0x00000000, 0x00000000, 0x00000000, "equal zero boundary"),
        (0x7FFFFFFF, 0x7FFFFFFF, 0x00000000, "equal max_signed_pos boundary"),
        (0x80000000, 0x80000000, 0x00000000, "equal min_signed_neg boundary"),
        (0xFFFFFFFF, 0xFFFFFFFF, 0x00000000, "equal max_unsigned boundary"),
    ]

    comparison_modes = [
        ("SLT", ALU_OP_SLT),
        ("SLTU", ALU_OP_SLTU),
    ]

    for op_name, alu_op in comparison_modes:
        for op_a, op_b, expected, label in test_cases:
            await _check_comparison(dut, op_name, alu_op, op_a, op_b, expected, label)

import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_branch_unit_signed_relational_boundaries(dut):
    """Verify BLT (0x4) and BGE (0x5) signed two's-complement boundary ordering."""
    blt_op = 0x4
    bge_op = 0x5

    # (rs1_data, rs2_data, expected_blt, label)
    # expected_bge is always the exact complement (1 - expected_blt).
    cases = [
        # Equal boundary values: zero, min signed, max signed, -1
        (0x00000000, 0x00000000, 0, "equal zero"),
        (0x80000000, 0x80000000, 0, "equal min negative"),
        (0x7FFFFFFF, 0x7FFFFFFF, 0, "equal max positive"),
        (0xFFFFFFFF, 0xFFFFFFFF, 0, "equal negative one"),
        # Adjacent negative pairs near min negative and negative one
        (0x80000000, 0x80000001, 1, "min negative < min negative + 1"),
        (0x80000001, 0x80000000, 0, "min negative + 1 > min negative"),
        (0xFFFFFFFF, 0xFFFFFFFE, 0, "-1 > -2"),
        (0xFFFFFFFE, 0xFFFFFFFF, 1, "-2 < -1"),
        # Adjacent positive pairs near max positive and small positive values
        (0x7FFFFFFE, 0x7FFFFFFF, 1, "max positive - 1 < max positive"),
        (0x7FFFFFFF, 0x7FFFFFFE, 0, "max positive > max positive - 1"),
        (0x00000002, 0x00000001, 0, "+2 > +1"),
        (0x00000001, 0x00000002, 1, "+1 < +2"),
        # Cross-zero pairs
        (0xFFFFFFFF, 0x00000000, 1, "-1 < 0"),
        (0x00000000, 0xFFFFFFFF, 0, "0 > -1"),
        (0xFFFFFFFF, 0x00000001, 1, "-1 < +1"),
        (0x00000001, 0xFFFFFFFF, 0, "+1 > -1"),
        # Extreme opposite-sign spans (overflow-prone if implemented via subtraction)
        (0x80000000, 0x7FFFFFFF, 1, "min negative < max positive"),
        (0x7FFFFFFF, 0x80000000, 0, "max positive > min negative"),
    ]

    for rs1, rs2, exp_blt, desc in cases:
        exp_bge = 1 - exp_blt

        dut.is_branch.value = 1
        dut.rs1_data.value = rs1
        dut.rs2_data.value = rs2
        dut.branch_op.value = blt_op
        await Timer(1, unit="ns")
        obs_blt = int(dut.branch_taken.value)
        assert obs_blt == exp_blt, (
            f"BLT (branch_op=0x{blt_op:X}) mismatch for {desc} "
            f"(rs1_data=0x{rs1:08X}, rs2_data=0x{rs2:08X}, is_branch=1): "
            f"expected {exp_blt}, got {obs_blt}"
        )

        dut.branch_op.value = bge_op
        await Timer(1, unit="ns")
        obs_bge = int(dut.branch_taken.value)
        assert obs_bge == exp_bge, (
            f"BGE (branch_op=0x{bge_op:X}) mismatch for {desc} "
            f"(rs1_data=0x{rs1:08X}, rs2_data=0x{rs2:08X}, is_branch=1): "
            f"expected {exp_bge}, got {obs_bge}"
        )

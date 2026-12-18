import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_branch_unit_reserved_funct3_suppression(dut):
    """Verify reserved funct3 encodings (0x2 and 0x3) keep taken=0 across all operand relations."""
    reserved_selectors = (0x2, 0x3)
    operand_pairs = (
        ("equal_zero", 0x00000000, 0x00000000),
        ("equal_nonzero", 0xA5A55A5A, 0xA5A55A5A),
        ("same_sign_pos_lt", 0x00000005, 0x0000000A),
        ("same_sign_pos_gt", 0x0000000A, 0x00000005),
        ("same_sign_neg_lt", 0xFFFFFFF0, 0xFFFFFFFF),
        ("same_sign_neg_gt", 0xFFFFFFFF, 0xFFFFFFF0),
        ("opposite_sign_extrema_neg_pos", 0x80000000, 0x7FFFFFFF),
        ("opposite_sign_extrema_pos_neg", 0x7FFFFFFF, 0x80000000),
    )

    for funct3 in reserved_selectors:
        for label, rs1_val, rs2_val in operand_pairs:
            dut.rs1_data.value = rs1_val
            dut.rs2_data.value = rs2_val
            dut.funct3.value = funct3

            await Timer(1, unit="ns")

            observed = int(dut.taken.value)
            assert observed == 0, (
                f"Case {label}: expected taken=0 for reserved funct3=0x{funct3:01X} "
                f"with rs1_data=0x{rs1_val:08X} and rs2_data=0x{rs2_val:08X}, got {observed}"
            )

import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_branch_unit_legal_selector_decoding(dut):
    """Verify legal branch_op selector decoding with active branch qualification."""
    legal_ops = (
        ("BEQ", 0x0),
        ("BNE", 0x1),
        ("BLT", 0x4),
        ("BGE", 0x5),
        ("BLTU", 0x6),
        ("BGEU", 0x7),
    )

    scenarios = (
        (
            "equal_nonzero",
            0xA5A55A5A,
            0xA5A55A5A,
            {0x0: 1, 0x1: 0, 0x4: 0, 0x5: 1, 0x6: 0, 0x7: 1},
        ),
        (
            "negative_vs_positive",
            0xFFFFFFFE,
            0x00000002,
            {0x0: 0, 0x1: 1, 0x4: 1, 0x5: 0, 0x6: 0, 0x7: 1},
        ),
        (
            "same_sign_ascending",
            0x00000010,
            0x00000020,
            {0x0: 0, 0x1: 1, 0x4: 1, 0x5: 0, 0x6: 1, 0x7: 0},
        ),
        (
            "same_sign_descending",
            0x00000020,
            0x00000010,
            {0x0: 0, 0x1: 1, 0x4: 0, 0x5: 1, 0x6: 0, 0x7: 1},
        ),
    )

    dut.is_branch.value = 1

    for label, rs1_val, rs2_val, expected_map in scenarios:
        dut.rs1_data.value = rs1_val
        dut.rs2_data.value = rs2_val

        for op_name, op_code in legal_ops:
            dut.branch_op.value = op_code
            await Timer(1, unit="ns")

            expected = expected_map[op_code]
            observed = int(dut.branch_taken.value)
            assert observed == expected, (
                f"[{label}] {op_name} (branch_op=0x{op_code:X}, "
                f"rs1_data=0x{rs1_val:08X}, rs2_data=0x{rs2_val:08X}, is_branch=1): "
                f"expected branch_taken={expected}, got {observed}"
            )

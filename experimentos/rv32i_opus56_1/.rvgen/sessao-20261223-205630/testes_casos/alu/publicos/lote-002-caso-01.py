import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_alu_operand_role_exchange(dut):
    """Exchanging operands under a constant selector follows left/right roles."""
    value_p = 0xF0000F0C
    value_q = 0x000000A4

    # (name, alu_op, result for (p, q), result for (q, p), order_sensitive)
    cases = [
        ("ADD", 0x0, 0xF0000FB0, 0xF0000FB0, False),
        ("SUB", 0x8, 0xF0000E68, 0x0FFFF198, True),
        ("SLL", 0x1, 0x0000F0C0, 0x000A4000, True),
        ("SLT", 0x2, 0x00000001, 0x00000000, True),
        ("SLTU", 0x3, 0x00000000, 0x00000001, True),
        ("XOR", 0x4, 0xF0000FA8, 0xF0000FA8, False),
        ("SRL", 0x5, 0x0F0000F0, 0x00000000, True),
        ("SRA", 0xD, 0xFF0000F0, 0x00000000, True),
        ("OR", 0x6, 0xF0000FAC, 0xF0000FAC, False),
        ("AND", 0x7, 0x00000004, 0x00000004, False),
    ]

    for name, alu_op, expected_original, expected_exchanged, order_sensitive in cases:
        # Support only: establish the baseline for the original operand order.
        dut.alu_op.value = alu_op
        dut.operand_a.value = value_p
        dut.operand_b.value = value_q
        await Timer(1, unit="ns")

        original = int(dut.result.value)
        assert original == expected_original, (
            f"{name} baseline alu_op=0x{alu_op:X} operand_a=0x{value_p:08X} "
            f"operand_b=0x{value_q:08X}: expected 0x{expected_original:08X}, "
            f"observed 0x{original:08X}"
        )

        # Focal stimulus: exchange the operands; alu_op is not driven again.
        dut.operand_a.value = value_q
        dut.operand_b.value = value_p
        await Timer(1, unit="ns")

        exchanged = int(dut.result.value)
        assert exchanged == expected_exchanged, (
            f"{name} exchanged alu_op=0x{alu_op:X} operand_a=0x{value_q:08X} "
            f"operand_b=0x{value_p:08X}: expected 0x{expected_exchanged:08X}, "
            f"observed 0x{exchanged:08X}"
        )

        if order_sensitive:
            assert exchanged != original, (
                f"{name} alu_op=0x{alu_op:X} is order-sensitive: expected the "
                f"exchanged result to differ from 0x{original:08X}, "
                f"observed 0x{exchanged:08X}"
            )
        else:
            assert exchanged == original, (
                f"{name} alu_op=0x{alu_op:X} is commutative: expected the "
                f"exchanged result to remain 0x{original:08X}, "
                f"observed 0x{exchanged:08X}"
            )

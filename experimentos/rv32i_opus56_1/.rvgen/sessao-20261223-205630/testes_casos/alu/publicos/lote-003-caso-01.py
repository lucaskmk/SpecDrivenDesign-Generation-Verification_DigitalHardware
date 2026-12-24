import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_alu_unassigned_selectors_force_zero(dut):
    """Unassigned alu_op values force result to zero for any operands."""
    ref_a = 0xF0000F0C
    ref_b = 0x000000A4
    add_op = 0x0
    add_expected = 0xF0000FB0
    zero_expected = 0x00000000

    unassigned_ops = (0x9, 0xA, 0xB, 0xC, 0xE, 0xF)
    operand_pairs = (
        ("reference", ref_a, ref_b),
        ("exchanged", ref_b, ref_a),
        ("all ones", 0xFFFFFFFF, 0xFFFFFFFF),
    )

    async def apply_and_check(label, alu_op, operand_a, operand_b, expected):
        dut.operand_a.value = operand_a
        dut.operand_b.value = operand_b
        dut.alu_op.value = alu_op
        await Timer(1, unit="ns")

        observed_value = dut.result.value
        assert observed_value.is_resolvable, (
            f"{label} alu_op=0x{alu_op:X} operand_a=0x{operand_a:08X} "
            f"operand_b=0x{operand_b:08X}: expected 0x{expected:08X}, "
            f"observed undefined bits {observed_value}"
        )
        observed = int(observed_value)
        assert observed == expected, (
            f"{label} alu_op=0x{alu_op:X} operand_a=0x{operand_a:08X} "
            f"operand_b=0x{operand_b:08X}: expected 0x{expected:08X}, "
            f"observed 0x{observed:08X}"
        )

    for alu_op in unassigned_ops:
        for pair_name, operand_a, operand_b in operand_pairs:
            # Support: a known nonzero result exposes any retained value.
            await apply_and_check(
                "Support ADD before unassigned selection",
                add_op,
                ref_a,
                ref_b,
                add_expected,
            )

            # Focal: the unassigned selector must clear all 32 result bits.
            await apply_and_check(
                f"Unassigned selector ({pair_name} pair)",
                alu_op,
                operand_a,
                operand_b,
                zero_expected,
            )

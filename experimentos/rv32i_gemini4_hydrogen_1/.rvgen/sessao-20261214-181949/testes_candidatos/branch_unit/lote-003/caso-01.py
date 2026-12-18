import cocotb
from cocotb.triggers import Timer

FUNCT3_BLTU = 0x6
FUNCT3_BGEU = 0x7


async def _eval_branch(dut, rs1_data: int, rs2_data: int, funct3: int) -> int:
    dut.rs1_data.value = rs1_data
    dut.rs2_data.value = rs2_data
    dut.funct3.value = funct3
    await Timer(1, unit="ns")
    return int(dut.taken.value)


@cocotb.test()
async def test_branch_unit_unsigned_relational(dut):
    """Verify BLTU (0x6) and BGEU (0x7) unsigned 32-bit comparisons, complementarity, and swap inversion."""
    equal_pairs = [
        ("equal_zero", 0x00000000, 0x00000000),
        ("equal_alternating", 0xA5A55A5A, 0xA5A55A5A),
    ]

    for label, a, b in equal_pairs:
        bltu_taken = await _eval_branch(dut, a, b, FUNCT3_BLTU)
        bgeu_taken = await _eval_branch(dut, a, b, FUNCT3_BGEU)

        assert bltu_taken == 0, (
            f"[{label}] BLTU (funct3=0x6) with rs1_data=0x{a:08X}, rs2_data=0x{b:08X}: "
            f"expected taken=0, got {bltu_taken}"
        )
        assert bgeu_taken == 1, (
            f"[{label}] BGEU (funct3=0x7) with rs1_data=0x{a:08X}, rs2_data=0x{b:08X}: "
            f"expected taken=1, got {bgeu_taken}"
        )
        assert bltu_taken != bgeu_taken, (
            f"[{label}] BLTU and BGEU must be complementary for rs1_data=0x{a:08X}, rs2_data=0x{b:08X}: "
            f"got BLTU={bltu_taken}, BGEU={bgeu_taken}"
        )

    distinct_pairs = [
        ("ordered_non_negative", 0x00000005, 0x0000000A),
        ("ordered_high_msb", 0xFFFFFFF0, 0xFFFFFFFF),
        ("opposite_sign_extrema", 0x80000000, 0x7FFFFFFF),
        ("opposite_sign_small_mag", 0xFFFFFFFF, 0x00000001),
        ("single_bit_lsb", 0x00000000, 0x00000001),
        ("single_bit_mid", 0x00000000, 0x00008000),
        ("single_bit_msb", 0x00000000, 0x80000000),
    ]

    for label, a, b in distinct_pairs:
        expected_bltu_ab = 1 if a < b else 0
        expected_bgeu_ab = 1 if a >= b else 0

        bltu_ab = await _eval_branch(dut, a, b, FUNCT3_BLTU)
        bgeu_ab = await _eval_branch(dut, a, b, FUNCT3_BGEU)

        assert bltu_ab == expected_bltu_ab, (
            f"[{label}] BLTU (funct3=0x6) with rs1_data=0x{a:08X}, rs2_data=0x{b:08X}: "
            f"expected taken={expected_bltu_ab}, got {bltu_ab}"
        )
        assert bgeu_ab == expected_bgeu_ab, (
            f"[{label}] BGEU (funct3=0x7) with rs1_data=0x{a:08X}, rs2_data=0x{b:08X}: "
            f"expected taken={expected_bgeu_ab}, got {bgeu_ab}"
        )
        assert bltu_ab != bgeu_ab, (
            f"[{label}] BLTU and BGEU must be complementary for rs1_data=0x{a:08X}, rs2_data=0x{b:08X}: "
            f"got BLTU={bltu_ab}, BGEU={bgeu_ab}"
        )

        expected_bltu_ba = 1 if b < a else 0
        expected_bgeu_ba = 1 if b >= a else 0

        bltu_ba = await _eval_branch(dut, b, a, FUNCT3_BLTU)
        bgeu_ba = await _eval_branch(dut, b, a, FUNCT3_BGEU)

        assert bltu_ba == expected_bltu_ba, (
            f"[{label}_swapped] BLTU (funct3=0x6) with rs1_data=0x{b:08X}, rs2_data=0x{a:08X}: "
            f"expected taken={expected_bltu_ba}, got {bltu_ba}"
        )
        assert bgeu_ba == expected_bgeu_ba, (
            f"[{label}_swapped] BGEU (funct3=0x7) with rs1_data=0x{b:08X}, rs2_data=0x{a:08X}: "
            f"expected taken={expected_bgeu_ba}, got {bgeu_ba}"
        )
        assert bltu_ba != bgeu_ba, (
            f"[{label}_swapped] BLTU and BGEU must be complementary for rs1_data=0x{b:08X}, rs2_data=0x{a:08X}: "
            f"got BLTU={bltu_ba}, BGEU={bgeu_ba}"
        )
        assert bltu_ba == (1 - bltu_ab), (
            f"[{label}] Swapping operands 0x{a:08X} and 0x{b:08X} must invert BLTU: "
            f"expected {1 - bltu_ab}, got {bltu_ba}"
        )
        assert bgeu_ba == (1 - bgeu_ab), (
            f"[{label}] Swapping operands 0x{a:08X} and 0x{b:08X} must invert BGEU: "
            f"expected {1 - bgeu_ab}, got {bgeu_ba}"
        )

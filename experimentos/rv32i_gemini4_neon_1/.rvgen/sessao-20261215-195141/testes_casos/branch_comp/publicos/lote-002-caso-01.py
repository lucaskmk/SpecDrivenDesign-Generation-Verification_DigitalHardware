import cocotb
from cocotb.triggers import Timer

FUNCT3_BLTU = 0x6
FUNCT3_BGEU = 0x7


async def _eval_unsigned_pair(dut, rs1: int, rs2: int) -> tuple[int, int]:
    """Hold (rs1_data, rs2_data) fixed and evaluate BLTU (0x6) then BGEU (0x7)."""
    dut.rs1_data.value = rs1
    dut.rs2_data.value = rs2

    dut.funct3.value = FUNCT3_BLTU
    await Timer(1, unit="ns")
    bltu_obs = int(dut.branch_cond.value)

    dut.funct3.value = FUNCT3_BGEU
    await Timer(1, unit="ns")
    bgeu_obs = int(dut.branch_cond.value)

    return bltu_obs, bgeu_obs


@cocotb.test()
async def test_branch_comp_unsigned_ordered(dut):
    """Verify unsigned 32-bit ordered branch comparisons BLTU (0x6) and BGEU (0x7)."""
    equal_cases = [
        ("equal zero", 0x00000000, 0x00000000),
        ("equal MSB-set", 0x80000000, 0x80000000),
        ("equal maximum unsigned", 0xFFFFFFFF, 0xFFFFFFFF),
    ]

    for label, rs1, rs2 in equal_cases:
        bltu_obs, bgeu_obs = await _eval_unsigned_pair(dut, rs1, rs2)

        assert bltu_obs == 0, (
            f"{label}: BLTU (funct3=0x{FUNCT3_BLTU:X}) with "
            f"rs1_data=0x{rs1:08X}, rs2_data=0x{rs2:08X}: "
            f"expected branch_cond=0, observed {bltu_obs}"
        )
        assert bgeu_obs == 1, (
            f"{label}: BGEU (funct3=0x{FUNCT3_BGEU:X}) with "
            f"rs1_data=0x{rs1:08X}, rs2_data=0x{rs2:08X}: "
            f"expected branch_cond=1, observed {bgeu_obs}"
        )
        assert bgeu_obs == (1 - bltu_obs), (
            f"{label}: complementarity mismatch for "
            f"rs1_data=0x{rs1:08X}, rs2_data=0x{rs2:08X}: "
            f"expected BGEU={1 - bltu_obs} (complement of BLTU={bltu_obs}), "
            f"observed BGEU={bgeu_obs}"
        )

    ordered_pairs = [
        ("positive same-sign", 0x00000005, 0x0000000A),
        ("unsigned extremes", 0x00000000, 0xFFFFFFFF),
        ("opposite-MSB small vs max", 0x00000001, 0xFFFFFFFF),
        ("MSB-crossover adjacent", 0x7FFFFFFF, 0x80000000),
        ("high-range equal-MSB", 0xFFFFFFFE, 0xFFFFFFFF),
    ]

    for label, low, high in ordered_pairs:
        bltu_lt, bgeu_lt = await _eval_unsigned_pair(dut, low, high)

        assert bltu_lt == 1, (
            f"{label} (rs1 < rs2): BLTU (funct3=0x{FUNCT3_BLTU:X}) with "
            f"rs1_data=0x{low:08X}, rs2_data=0x{high:08X}: "
            f"expected branch_cond=1, observed {bltu_lt}"
        )
        assert bgeu_lt == 0, (
            f"{label} (rs1 < rs2): BGEU (funct3=0x{FUNCT3_BGEU:X}) with "
            f"rs1_data=0x{low:08X}, rs2_data=0x{high:08X}: "
            f"expected branch_cond=0, observed {bgeu_lt}"
        )
        assert bgeu_lt == (1 - bltu_lt), (
            f"{label} (rs1 < rs2): complementarity mismatch for "
            f"rs1_data=0x{low:08X}, rs2_data=0x{high:08X}: "
            f"expected BGEU={1 - bltu_lt} (complement of BLTU={bltu_lt}), "
            f"observed BGEU={bgeu_lt}"
        )

        bltu_gt, bgeu_gt = await _eval_unsigned_pair(dut, high, low)

        assert bltu_gt == 0, (
            f"{label} (rs1 > rs2): BLTU (funct3=0x{FUNCT3_BLTU:X}) with "
            f"rs1_data=0x{high:08X}, rs2_data=0x{low:08X}: "
            f"expected branch_cond=0, observed {bltu_gt}"
        )
        assert bgeu_gt == 1, (
            f"{label} (rs1 > rs2): BGEU (funct3=0x{FUNCT3_BGEU:X}) with "
            f"rs1_data=0x{high:08X}, rs2_data=0x{low:08X}: "
            f"expected branch_cond=1, observed {bgeu_gt}"
        )
        assert bgeu_gt == (1 - bltu_gt), (
            f"{label} (rs1 > rs2): complementarity mismatch for "
            f"rs1_data=0x{high:08X}, rs2_data=0x{low:08X}: "
            f"expected BGEU={1 - bltu_gt} (complement of BLTU={bltu_gt}), "
            f"observed BGEU={bgeu_gt}"
        )

        assert bltu_gt == (1 - bltu_lt), (
            f"{label}: BLTU (funct3=0x{FUNCT3_BLTU:X}) operand-order asymmetry failed "
            f"when swapping 0x{low:08X} and 0x{high:08X}: "
            f"expected swapped={1 - bltu_lt}, observed {bltu_gt}"
        )
        assert bgeu_gt == (1 - bgeu_lt), (
            f"{label}: BGEU (funct3=0x{FUNCT3_BGEU:X}) operand-order asymmetry failed "
            f"when swapping 0x{low:08X} and 0x{high:08X}: "
            f"expected swapped={1 - bgeu_lt}, observed {bgeu_gt}"
        )

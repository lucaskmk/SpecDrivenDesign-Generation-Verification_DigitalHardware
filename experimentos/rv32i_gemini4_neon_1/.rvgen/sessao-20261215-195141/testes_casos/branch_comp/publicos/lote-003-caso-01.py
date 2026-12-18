import cocotb
from cocotb.triggers import Timer

FUNCT3_BLT = 0x4
FUNCT3_BGE = 0x5


async def _eval_blt_bge(dut, rs1: int, rs2: int) -> tuple[int, int]:
    """Hold (rs1_data, rs2_data) fixed and evaluate BLT (0x4) then BGE (0x5)."""
    dut.rs1_data.value = rs1
    dut.rs2_data.value = rs2
    dut.funct3.value = FUNCT3_BLT
    await Timer(1, unit="ns")
    blt_val = int(dut.branch_cond.value)

    dut.funct3.value = FUNCT3_BGE
    await Timer(1, unit="ns")
    bge_val = int(dut.branch_cond.value)

    return blt_val, bge_val


@cocotb.test()
async def test_branch_comp_signed_ordered_blt_bge(dut):
    """Verify 32-bit two's-complement signed ordered comparisons (BLT/BGE)."""
    # 1. Equal operand pairs: BLT=0, BGE=1 (zero, minimum signed value, all-ones)
    equal_cases = [
        ("equal_zero", 0x00000000),
        ("equal_int_min", 0x80000000),
        ("equal_all_ones", 0xFFFFFFFF),
    ]

    for label, operand in equal_cases:
        blt_obs, bge_obs = await _eval_blt_bge(dut, operand, operand)

        assert blt_obs == 0, (
            f"[{label}] BLT (funct3=0x{FUNCT3_BLT:X}) with "
            f"rs1_data=0x{operand:08X}, rs2_data=0x{operand:08X}: "
            f"expected branch_cond=0, observed {blt_obs}"
        )
        assert bge_obs == 1, (
            f"[{label}] BGE (funct3=0x{FUNCT3_BGE:X}) with "
            f"rs1_data=0x{operand:08X}, rs2_data=0x{operand:08X}: "
            f"expected branch_cond=1, observed {bge_obs}"
        )
        assert bge_obs == (1 - blt_obs), (
            f"[{label}] Complementarity violation for "
            f"rs1_data=0x{operand:08X}, rs2_data=0x{operand:08X}: "
            f"expected BGE={1 - blt_obs} (complement of BLT={blt_obs}), observed {bge_obs}"
        )

    # 2. Distinct signed ordered pairs (smaller, larger) evaluated in both operand orders
    ordered_cases = [
        ("same_sign_positive", 0x00000005, 0x0000000A),
        ("same_sign_negative", 0xFFFFFFFE, 0xFFFFFFFF),
        ("opposite_sign_neg_vs_pos", 0xFFFFFFFF, 0x00000001),
        ("signed_wraparound_extremes", 0x80000000, 0x7FFFFFFF),
        ("signed_extreme_min_vs_zero", 0x80000000, 0x00000000),
        ("signed_extreme_zero_vs_max", 0x00000000, 0x7FFFFFFF),
    ]

    for label, smaller, larger in ordered_cases:
        # Forward order: signed(rs1_data) < signed(rs2_data) => BLT=1, BGE=0
        blt_fwd, bge_fwd = await _eval_blt_bge(dut, smaller, larger)

        assert blt_fwd == 1, (
            f"[{label}/fwd] BLT (funct3=0x{FUNCT3_BLT:X}) with "
            f"rs1_data=0x{smaller:08X}, rs2_data=0x{larger:08X}: "
            f"expected branch_cond=1, observed {blt_fwd}"
        )
        assert bge_fwd == 0, (
            f"[{label}/fwd] BGE (funct3=0x{FUNCT3_BGE:X}) with "
            f"rs1_data=0x{smaller:08X}, rs2_data=0x{larger:08X}: "
            f"expected branch_cond=0, observed {bge_fwd}"
        )
        assert bge_fwd == (1 - blt_fwd), (
            f"[{label}/fwd] Complementarity violation for "
            f"rs1_data=0x{smaller:08X}, rs2_data=0x{larger:08X}: "
            f"expected BGE={1 - blt_fwd} (complement of BLT={blt_fwd}), observed {bge_fwd}"
        )

        # Swapped order: signed(rs1_data) > signed(rs2_data) => BLT=0, BGE=1
        blt_rev, bge_rev = await _eval_blt_bge(dut, larger, smaller)

        assert blt_rev == 0, (
            f"[{label}/rev] BLT (funct3=0x{FUNCT3_BLT:X}) with "
            f"rs1_data=0x{larger:08X}, rs2_data=0x{smaller:08X}: "
            f"expected branch_cond=0, observed {blt_rev}"
        )
        assert bge_rev == 1, (
            f"[{label}/rev] BGE (funct3=0x{FUNCT3_BGE:X}) with "
            f"rs1_data=0x{larger:08X}, rs2_data=0x{smaller:08X}: "
            f"expected branch_cond=1, observed {bge_rev}"
        )
        assert bge_rev == (1 - blt_rev), (
            f"[{label}/rev] Complementarity violation for "
            f"rs1_data=0x{larger:08X}, rs2_data=0x{smaller:08X}: "
            f"expected BGE={1 - blt_rev} (complement of BLT={blt_rev}), observed {bge_rev}"
        )

        # Asymmetry: swapping distinct operands must invert both BLT and BGE
        assert blt_rev == (1 - blt_fwd), (
            f"[{label}] Operand-swap asymmetry violation for BLT on "
            f"(0x{smaller:08X}, 0x{larger:08X}): expected reversed BLT={1 - blt_fwd}, "
            f"observed {blt_rev}"
        )
        assert bge_rev == (1 - bge_fwd), (
            f"[{label}] Operand-swap asymmetry violation for BGE on "
            f"(0x{smaller:08X}, 0x{larger:08X}): expected reversed BGE={1 - bge_fwd}, "
            f"observed {bge_rev}"
        )

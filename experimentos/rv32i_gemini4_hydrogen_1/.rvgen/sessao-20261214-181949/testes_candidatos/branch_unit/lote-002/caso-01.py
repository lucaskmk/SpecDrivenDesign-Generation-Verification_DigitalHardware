import cocotb
from cocotb.triggers import Timer

FUNCT3_BLT = 0x4
FUNCT3_BGE = 0x5


def _to_signed32(value: int) -> int:
    masked = value & 0xFFFFFFFF
    if masked & 0x80000000:
        return masked - 0x100000000
    return masked


async def _eval_branch(dut, rs1: int, rs2: int, funct3: int) -> int:
    dut.rs1_data.value = rs1 & 0xFFFFFFFF
    dut.rs2_data.value = rs2 & 0xFFFFFFFF
    dut.funct3.value = funct3 & 0x7
    await Timer(1, unit="ns")
    return int(dut.taken.value)


@cocotb.test()
async def test_branch_unit_signed_relational(dut):
    """Verify BLT (0x4) and BGE (0x5) signed two's-complement comparisons and swap asymmetry."""
    equal_pairs = [
        ("equal_zero", 0x00000000, 0x00000000),
        ("equal_alternating", 0xA5A55A5A, 0xA5A55A5A),
    ]

    distinct_pairs = [
        ("both_non_negative", 0x00000005, 0x0000000A),
        ("both_negative", 0xFFFFFFF0, 0xFFFFFFFF),
        ("opposite_sign_extrema", 0x80000000, 0x7FFFFFFF),
        ("opposite_sign_small", 0xFFFFFFFF, 0x00000001),
        ("lsb_diff", 0x00000000, 0x00000001),
        ("msb_diff", 0x00000000, 0x80000000),
    ]

    for label, rs1, rs2 in equal_pairs:
        blt_taken = await _eval_branch(dut, rs1, rs2, FUNCT3_BLT)
        bge_taken = await _eval_branch(dut, rs1, rs2, FUNCT3_BGE)

        assert blt_taken == 0, (
            f"[{label}] funct3=0x{FUNCT3_BLT:X} expected taken=0 for "
            f"rs1_data=0x{rs1:08X}, rs2_data=0x{rs2:08X}, got {blt_taken}"
        )
        assert bge_taken == 1, (
            f"[{label}] funct3=0x{FUNCT3_BGE:X} expected taken=1 for "
            f"rs1_data=0x{rs1:08X}, rs2_data=0x{rs2:08X}, got {bge_taken}"
        )
        assert bge_taken == (1 - blt_taken), (
            f"[{label}] expected BGE (0x{FUNCT3_BGE:X}) to complement BLT (0x{FUNCT3_BLT:X}), "
            f"got BLT={blt_taken}, BGE={bge_taken}"
        )

    for label, rs1, rs2 in distinct_pairs:
        s1 = _to_signed32(rs1)
        s2 = _to_signed32(rs2)
        expected_blt = 1 if s1 < s2 else 0
        expected_bge = 1 if s1 >= s2 else 0

        blt_fwd = await _eval_branch(dut, rs1, rs2, FUNCT3_BLT)
        bge_fwd = await _eval_branch(dut, rs1, rs2, FUNCT3_BGE)

        assert blt_fwd == expected_blt, (
            f"[{label}] funct3=0x{FUNCT3_BLT:X} expected taken={expected_blt} for "
            f"rs1_data=0x{rs1:08X}, rs2_data=0x{rs2:08X}, got {blt_fwd}"
        )
        assert bge_fwd == expected_bge, (
            f"[{label}] funct3=0x{FUNCT3_BGE:X} expected taken={expected_bge} for "
            f"rs1_data=0x{rs1:08X}, rs2_data=0x{rs2:08X}, got {bge_fwd}"
        )
        assert bge_fwd == (1 - blt_fwd), (
            f"[{label}] expected BGE (0x{FUNCT3_BGE:X}) to complement BLT (0x{FUNCT3_BLT:X}), "
            f"got BLT={blt_fwd}, BGE={bge_fwd}"
        )

        # Swapped operand order for each distinct pair
        expected_blt_swapped = 1 if s2 < s1 else 0
        expected_bge_swapped = 1 if s2 >= s1 else 0

        blt_rev = await _eval_branch(dut, rs2, rs1, FUNCT3_BLT)
        bge_rev = await _eval_branch(dut, rs2, rs1, FUNCT3_BGE)

        assert blt_rev == expected_blt_swapped, (
            f"[{label}_swapped] funct3=0x{FUNCT3_BLT:X} expected taken={expected_blt_swapped} for "
            f"rs1_data=0x{rs2:08X}, rs2_data=0x{rs1:08X}, got {blt_rev}"
        )
        assert bge_rev == expected_bge_swapped, (
            f"[{label}_swapped] funct3=0x{FUNCT3_BGE:X} expected taken={expected_bge_swapped} for "
            f"rs1_data=0x{rs2:08X}, rs2_data=0x{rs1:08X}, got {bge_rev}"
        )
        assert bge_rev == (1 - blt_rev), (
            f"[{label}_swapped] expected BGE (0x{FUNCT3_BGE:X}) to complement BLT (0x{FUNCT3_BLT:X}), "
            f"got BLT={blt_rev}, BGE={bge_rev}"
        )
        assert blt_rev == (1 - blt_fwd), (
            f"[{label}] swapping distinct operands must invert BLT (0x{FUNCT3_BLT:X}): "
            f"forward={blt_fwd}, swapped={blt_rev}"
        )
        assert bge_rev == (1 - bge_fwd), (
            f"[{label}] swapping distinct operands must invert BGE (0x{FUNCT3_BGE:X}): "
            f"forward={bge_fwd}, swapped={bge_rev}"
        )

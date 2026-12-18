import cocotb
from cocotb.triggers import Timer

FUNCT3_BEQ = 0x0
FUNCT3_BNE = 0x1


async def _eval_branch_cond(dut, rs1_data: int, rs2_data: int, funct3: int) -> int:
    """Drive branch_comp inputs and return the combinational branch_cond output."""
    dut.rs1_data.value = rs1_data & 0xFFFFFFFF
    dut.rs2_data.value = rs2_data & 0xFFFFFFFF
    dut.funct3.value = funct3 & 0x7
    await Timer(1, unit="ns")
    return int(dut.branch_cond.value)


@cocotb.test()
async def test_branch_comp_equality_class_discrimination(dut):
    """Verify BEQ/BNE discrimination and complementarity on equal and unequal pairs."""
    # Representative equal (zero, MSB-set) and unequal (positive, LSB-only, MSB-only) pairs.
    operand_pairs = [
        ("equal_zero", 0x00000000, 0x00000000, True),
        ("equal_msb_min", 0x80000000, 0x80000000, True),
        ("equal_all_ones", 0xFFFFFFFF, 0xFFFFFFFF, True),
        ("unequal_positive", 0x00000005, 0x0000000A, False),
        ("unequal_lsb_only", 0x00000000, 0x00000001, False),
        ("unequal_msb_only", 0x00000000, 0x80000000, False),
        ("unequal_msb_only_high", 0xFFFFFFFF, 0x7FFFFFFF, False),
    ]

    for label, rs1_val, rs2_val, is_equal in operand_pairs:
        expected_beq = 1 if is_equal else 0
        expected_bne = 0 if is_equal else 1

        # Hold operand pair fixed while switching between BEQ (0x0) and BNE (0x1).
        observed_beq = await _eval_branch_cond(dut, rs1_val, rs2_val, FUNCT3_BEQ)
        assert observed_beq == expected_beq, (
            f"[{label}] BEQ (funct3=0x{FUNCT3_BEQ:X}) with "
            f"rs1_data=0x{rs1_val:08X}, rs2_data=0x{rs2_val:08X}: "
            f"expected branch_cond={expected_beq}, observed {observed_beq}"
        )

        dut.funct3.value = FUNCT3_BNE
        await Timer(1, unit="ns")
        observed_bne = int(dut.branch_cond.value)
        assert observed_bne == expected_bne, (
            f"[{label}] BNE (funct3=0x{FUNCT3_BNE:X}) with "
            f"rs1_data=0x{rs1_val:08X}, rs2_data=0x{rs2_val:08X}: "
            f"expected branch_cond={expected_bne}, observed {observed_bne}"
        )

        assert observed_bne == (1 - observed_beq), (
            f"[{label}] BNE/BEQ complementarity failed for "
            f"rs1_data=0x{rs1_val:08X}, rs2_data=0x{rs2_val:08X}: "
            f"expected BNE={1 - observed_beq} (complement of BEQ={observed_beq}), "
            f"observed BNE={observed_bne}"
        )

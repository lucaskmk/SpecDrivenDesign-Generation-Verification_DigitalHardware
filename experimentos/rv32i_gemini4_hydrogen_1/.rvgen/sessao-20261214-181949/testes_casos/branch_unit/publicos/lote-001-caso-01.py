import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_branch_unit_equality_and_inequality(dut):
    """Verify BEQ and BNE symmetry, all-zero equality, and LSB/MSB single-bit differences."""
    cases = [
        # (rs1_data, rs2_data, expected_beq, expected_bne, label)
        (0x00000000, 0x00000000, 1, 0, "equal all-zero"),
        (0x00000005, 0x0000000A, 0, 1, "distinct non-zero"),
        (0x0000000A, 0x00000005, 0, 1, "distinct non-zero swapped"),
        (0x00000000, 0x00000001, 0, 1, "LSB difference"),
        (0x00000001, 0x00000000, 0, 1, "LSB difference swapped"),
        (0x00000000, 0x80000000, 0, 1, "MSB difference"),
        (0x80000000, 0x00000000, 0, 1, "MSB difference swapped"),
    ]

    for rs1, rs2, exp_beq, exp_bne, label in cases:
        for funct3, expected, mnemonic in (
            (0x0, exp_beq, "BEQ"),
            (0x1, exp_bne, "BNE"),
        ):
            dut.rs1_data.value = rs1
            dut.rs2_data.value = rs2
            dut.funct3.value = funct3
            await Timer(1, unit="ns")

            observed = int(dut.taken.value)
            assert observed == expected, (
                f"{mnemonic} ({label}): expected taken={expected}, got {observed} "
                f"for funct3=0x{funct3:X}, rs1_data=0x{rs1:08X}, rs2_data=0x{rs2:08X}"
            )

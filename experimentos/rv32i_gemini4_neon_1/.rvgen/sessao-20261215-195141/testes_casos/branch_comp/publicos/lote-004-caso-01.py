import cocotb
from cocotb.triggers import Timer


async def _drive_and_check_deasserted(dut, funct3, rs1_data, rs2_data, relation_label):
    """Drive branch_comp inputs and assert branch_cond stays deasserted."""
    dut.rs1_data.value = rs1_data
    dut.rs2_data.value = rs2_data
    dut.funct3.value = funct3

    await Timer(1, unit="ns")

    observed = int(dut.branch_cond.value)
    expected = 0
    assert observed == expected, (
        f"Unassigned funct3=0x{funct3:X} ({relation_label}) with "
        f"rs1_data=0x{rs1_data:08X}, rs2_data=0x{rs2_data:08X}: "
        f"expected branch_cond={expected}, observed {observed}"
    )


@cocotb.test()
async def test_branch_comp_unassigned_funct3_deasserts_branch_cond(dut):
    """Verify unassigned funct3 encodings 0x2 and 0x3 always drive branch_cond low."""
    unassigned_funct3_encodings = (0x2, 0x3)
    representative_operand_pairs = (
        ("equal zero", 0x00000000, 0x00000000),
        ("equal sign-bit-set", 0x80000000, 0x80000000),
        ("same-sign positive rs1 < rs2", 0x00000005, 0x0000000A),
        ("same-sign positive rs1 > rs2", 0x0000000A, 0x00000005),
        ("same-sign negative rs1 < rs2", 0xFFFFFFFE, 0xFFFFFFFF),
        ("same-sign negative rs1 > rs2", 0xFFFFFFFF, 0xFFFFFFFE),
        ("opposite-sign negative rs1 vs positive rs2", 0xFFFFFFFF, 0x00000001),
        ("opposite-sign positive rs1 vs negative rs2", 0x00000001, 0xFFFFFFFF),
    )

    for funct3 in unassigned_funct3_encodings:
        for relation_label, rs1_data, rs2_data in representative_operand_pairs:
            await _drive_and_check_deasserted(
                dut, funct3, rs1_data, rs2_data, relation_label
            )

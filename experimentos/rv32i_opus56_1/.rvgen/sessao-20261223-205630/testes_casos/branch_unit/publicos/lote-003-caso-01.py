import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_funct3_change_from_beq_to_bne_takes_branch_when_unequal(dut):
    """Changing only funct3 from BEQ to BNE must make an unequal pair taken."""
    funct3_beq = 0x0
    funct3_bne = 0x1
    is_branch = 1
    rs1_data = 0x00000001
    rs2_data = 0x00000002

    # Support baseline: BEQ with unequal operands is not taken.
    dut.is_branch.value = is_branch
    dut.funct3.value = funct3_beq
    dut.rs1_data.value = rs1_data
    dut.rs2_data.value = rs2_data

    await Timer(1, unit="ns")

    expected = 0
    observed = dut.branch_taken.value
    assert observed == expected, (
        f"BEQ support baseline: is_branch={is_branch} funct3=0x{funct3_beq:X} "
        f"rs1_data=0x{rs1_data:08X} rs2_data=0x{rs2_data:08X}: "
        f"expected branch_taken={expected}, observed {observed}"
    )

    # Focal change: only funct3 is driven; all other inputs hold their values.
    dut.funct3.value = funct3_bne

    await Timer(1, unit="ns")

    expected = 1
    observed = dut.branch_taken.value
    assert observed == expected, (
        f"BNE after changing only funct3: is_branch={is_branch} "
        f"funct3=0x{funct3_bne:X} "
        f"rs1_data=0x{rs1_data:08X} rs2_data=0x{rs2_data:08X}: "
        f"expected branch_taken={expected}, observed {observed}"
    )

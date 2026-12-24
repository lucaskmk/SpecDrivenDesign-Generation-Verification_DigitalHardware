import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_beq_taken_when_operands_equal(dut):
    """BEQ with equal operands and an active branch must be taken."""
    is_branch = 1
    funct3 = 0x0
    rs1_data = 0x00000005
    rs2_data = 0x00000005
    expected = 1

    dut.is_branch.value = is_branch
    dut.funct3.value = funct3
    dut.rs1_data.value = rs1_data
    dut.rs2_data.value = rs2_data

    await Timer(1, unit="ns")

    observed = dut.branch_taken.value
    assert observed == expected, (
        f"BEQ: is_branch={is_branch} funct3=0x{funct3:X} "
        f"rs1_data=0x{rs1_data:08X} rs2_data=0x{rs2_data:08X}: "
        f"expected branch_taken={expected}, observed {observed}"
    )

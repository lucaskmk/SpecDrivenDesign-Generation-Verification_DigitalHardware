import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_inactive_is_branch_suppresses_true_beq_condition(dut):
    """An inactive is_branch must suppress a BEQ condition that is true."""
    funct3 = 0x0
    rs1_data = 0x00000005
    rs2_data = 0x00000005

    def check(role, is_branch, expected):
        observed = dut.branch_taken.value
        assert observed == expected, (
            f"{role}: is_branch={is_branch} funct3=0x{funct3:X} "
            f"rs1_data=0x{rs1_data:08X} rs2_data=0x{rs2_data:08X}: "
            f"expected branch_taken={expected}, observed {observed}"
        )

    # Support only: confirm the selected condition is true for these operands.
    dut.is_branch.value = 1
    dut.funct3.value = funct3
    dut.rs1_data.value = rs1_data
    dut.rs2_data.value = rs2_data
    await Timer(1, unit="ns")
    check("Support, BEQ with active qualifier", 1, 1)

    # Focal check: only is_branch changes, so it alone causes the suppression.
    dut.is_branch.value = 0
    await Timer(1, unit="ns")
    check("BEQ with inactive qualifier", 0, 0)

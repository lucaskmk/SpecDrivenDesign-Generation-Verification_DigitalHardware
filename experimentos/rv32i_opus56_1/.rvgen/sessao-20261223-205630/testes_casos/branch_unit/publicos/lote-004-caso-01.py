import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_blt_taken_when_rs1_less_than_rs2(dut):
    """BLT must be taken when rs1_data (left) is less than rs2_data (right)."""
    is_branch = 1
    funct3 = 0x4  # BLT
    lesser = 0x00000001
    greater = 0x00000002

    async def settle_and_check(step, rs1_data, rs2_data, expected):
        await Timer(1, unit="ns")
        observed = dut.branch_taken.value
        assert observed == expected, (
            f"BLT {step}: is_branch={is_branch} funct3=0x{funct3:X} "
            f"rs1_data=0x{rs1_data:08X} rs2_data=0x{rs2_data:08X}: "
            f"expected branch_taken={expected}, observed {observed}"
        )

    # Support: the greater value on rs1_data gives a not-taken baseline.
    dut.is_branch.value = is_branch
    dut.funct3.value = funct3
    dut.rs1_data.value = greater
    dut.rs2_data.value = lesser
    await settle_and_check("support (rs1 > rs2)", greater, lesser, 0)

    # Focal: exchange only the operands; is_branch and funct3 stay constant.
    dut.rs1_data.value = lesser
    dut.rs2_data.value = greater
    await settle_and_check("focal (rs1 < rs2)", lesser, greater, 1)

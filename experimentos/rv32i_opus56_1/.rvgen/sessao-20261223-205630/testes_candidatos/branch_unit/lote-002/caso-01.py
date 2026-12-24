import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_beq_not_taken_when_operands_unequal(dut):
    """An active BEQ must not be taken once rs2_data differs from rs1_data."""
    is_branch = 1
    funct3 = 0x0
    rs1_data = 0x00000005
    rs2_equal = 0x00000005
    rs2_unequal = 0x00000006

    async def settle_and_check(phase, rs2_data, expected):
        await Timer(1, unit="ns")
        observed = dut.branch_taken.value
        assert observed == expected, (
            f"BEQ {phase}: is_branch={is_branch} funct3=0x{funct3:X} "
            f"rs1_data=0x{rs1_data:08X} rs2_data=0x{rs2_data:08X}: "
            f"expected branch_taken={expected}, observed {observed}"
        )

    # Initialize every input to a known value.
    dut.is_branch.value = is_branch
    dut.funct3.value = funct3
    dut.rs1_data.value = rs1_data
    dut.rs2_data.value = rs2_equal

    # Support only: establish the taken baseline with equal operands.
    await settle_and_check("support baseline (equal operands)", rs2_equal, 1)

    # Focal: change only rs2_data so the BEQ condition becomes false.
    dut.rs2_data.value = rs2_unequal
    await settle_and_check("focal check (unequal operands)", rs2_unequal, 0)

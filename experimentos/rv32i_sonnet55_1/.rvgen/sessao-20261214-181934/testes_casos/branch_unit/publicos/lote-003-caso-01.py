import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_branch_unit_bne_selected_taken_on_differing_operands(dut):
    """BNE (funct3=0x1) is taken on the differing pair (0x80000000, 0x00000001)."""
    rs1_value = 0x80000000
    rs2_value = 0x00000001

    # Independent initialization of every input (no clock, no reset on this entity)
    dut.rs1_data.value = rs1_value
    dut.rs2_data.value = rs2_value
    dut.funct3.value = 0x4  # BLT baseline (support only)
    dut.is_branch.value = 1
    await Timer(1, unit="ns")

    # Support only: BLT baseline precondition, not new coverage
    baseline = int(dut.taken.value)
    assert baseline == 1, (
        f"Baseline BLT with rs1_data=0x80000000, rs2_data=0x00000001, funct3=0x4, "
        f"is_branch=1: expected taken=1, observed taken={baseline}"
    )

    # Focal change: only funct3 changes, to BNE (0x1)
    dut.funct3.value = 0x1
    await Timer(1, unit="ns")

    observed = int(dut.taken.value)
    assert observed == 1, (
        f"BNE with rs1_data=0x80000000, rs2_data=0x00000001, funct3=0x1, "
        f"is_branch=1: expected taken=1, observed taken={observed}"
    )

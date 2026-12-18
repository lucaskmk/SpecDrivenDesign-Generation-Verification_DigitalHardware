import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_branch_unit_is_branch_gate_forces_taken_low(dut):
    """Gate check: with a true BLT condition, only is_branch decides taken."""
    # Fixed operands: signed less (0x80000000 < 0x00000001), unsigned greater.
    rs1_value = 0x80000000
    rs2_value = 0x00000001
    funct3_blt = 0x4

    # Drive every input to a known value (no clock or reset on this entity).
    dut.rs1_data.value = rs1_value
    dut.rs2_data.value = rs2_value
    dut.funct3.value = funct3_blt
    dut.is_branch.value = 1
    await Timer(1, unit="ns")

    # Support precondition: the BLT condition is true and the gate is open.
    observed = int(dut.taken.value)
    assert observed == 1, (
        f"BLT rs1_data=0x80000000, rs2_data=0x00000001, funct3=0x4, "
        f"is_branch=1 (precondition): expected taken=1, observed taken={observed}"
    )

    # Focal: change only is_branch to 0; operands and funct3 stay fixed.
    dut.is_branch.value = 0
    await Timer(1, unit="ns")
    observed = int(dut.taken.value)
    assert observed == 0, (
        f"BLT rs1_data=0x80000000, rs2_data=0x00000001, funct3=0x4, "
        f"is_branch=0: expected taken=0 (gate closed), observed taken={observed}"
    )

    # Restore only is_branch to 1; the true condition must be exposed again.
    dut.is_branch.value = 1
    await Timer(1, unit="ns")
    observed = int(dut.taken.value)
    assert observed == 1, (
        f"BLT rs1_data=0x80000000, rs2_data=0x00000001, funct3=0x4, "
        f"is_branch restored to 1: expected taken=1, observed taken={observed}"
    )

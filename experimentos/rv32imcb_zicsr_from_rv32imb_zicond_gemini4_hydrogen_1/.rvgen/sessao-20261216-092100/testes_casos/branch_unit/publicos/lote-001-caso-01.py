import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_branch_unit_beq_gating_deasserted(dut):
    dut.rs1_data.value = 0x12345678
    dut.rs2_data.value = 0x12345678
    dut.branch_op.value = 0x0
    dut.is_branch.value = 0

    await Timer(1, unit="ns")

    observed = int(dut.branch_taken.value)
    assert observed == 0, (
        "Expected branch_taken=0 when is_branch=0 for satisfied BEQ "
        f"(rs1_data=0x12345678, rs2_data=0x12345678, branch_op=0x0), got {observed}"
    )

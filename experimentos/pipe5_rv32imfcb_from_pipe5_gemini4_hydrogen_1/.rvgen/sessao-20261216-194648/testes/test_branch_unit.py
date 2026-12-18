import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_branch_unit_beq_taken_smoke(dut):
    dut.rs1_data.value = 0x12345678
    dut.rs2_data.value = 0x12345678
    dut.branch_op.value = 0x0
    dut.is_branch.value = 1

    await Timer(1, unit="ns")

    observed = int(dut.branch_taken.value)
    assert observed == 1, (
        f"Expected branch_taken=1 for BEQ (0x12345678 == 0x12345678, is_branch=1), got {observed}"
    )

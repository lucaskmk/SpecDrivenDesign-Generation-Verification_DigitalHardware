import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_branch_comp_smoke_beq(dut):
    """Verify BEQ asserts branch_cond when rs1_data equals rs2_data."""
    dut.rs1_data.value = 0x00000005
    dut.rs2_data.value = 0x00000005
    dut.funct3.value = 0x0

    await Timer(1, unit="ns")

    observed = int(dut.branch_cond.value)
    expected = 1
    assert observed == expected, (
        f"BEQ (funct3=0x0) with rs1_data=0x00000005, rs2_data=0x00000005: "
        f"expected branch_cond={expected}, observed {observed}"
    )

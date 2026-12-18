import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_branch_unit_smoke(dut):
    """Smoke test: verify BEQ sets taken=1 when rs1_data equals rs2_data."""
    dut.rs1_data.value = 0x00000005
    dut.rs2_data.value = 0x00000005
    dut.funct3.value = 0x0

    await Timer(1, unit="ns")

    observed = int(dut.taken.value)
    assert observed == 1, (
        f"Expected taken=1 for funct3=0x0 with rs1_data=0x00000005 and rs2_data=0x00000005, got {observed}"
    )

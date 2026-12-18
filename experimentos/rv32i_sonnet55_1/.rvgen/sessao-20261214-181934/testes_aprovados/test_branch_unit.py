import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_branch_unit(dut):
    """Smoke test: BLT is taken for signed less-than operands (0x80000000 < 0x00000001)."""
    # Drive every input to a known value (no clock or reset on this entity)
    dut.rs1_data.value = 0x80000000
    dut.rs2_data.value = 0x00000001
    dut.funct3.value = 0x4  # BLT
    dut.is_branch.value = 1

    # Wait for combinational settling before sampling
    await Timer(1, unit="ns")

    observed = int(dut.taken.value)
    assert observed == 1, (
        f"BLT with rs1_data=0x80000000, rs2_data=0x00000001, funct3=0x4, "
        f"is_branch=1: expected taken=1, observed taken={observed}"
    )

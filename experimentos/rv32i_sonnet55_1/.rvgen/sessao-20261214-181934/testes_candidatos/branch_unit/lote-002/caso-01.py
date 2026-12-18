import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_branch_unit_bltu_unsigned_decode(dut):
    """BLTU on (0x80000000, 0x00000001) must give taken=0; only funct3 changes from BLT."""
    # Fixed operand pair: signed-less / unsigned-greater
    rs1 = 0x80000000
    rs2 = 0x00000001
    funct3_blt = 0x4
    funct3_bltu = 0x6

    # Drive every input to a known value (no clock or reset on this entity)
    dut.rs1_data.value = rs1
    dut.rs2_data.value = rs2
    dut.funct3.value = funct3_blt
    dut.is_branch.value = 1

    # Support: BLT baseline (repeats the existing witness, not new coverage)
    await Timer(1, unit="ns")
    baseline = int(dut.taken.value)
    assert baseline == 1, (
        f"BLT baseline with rs1_data=0x80000000, rs2_data=0x00000001, "
        f"funct3=0x4, is_branch=1: expected taken=1, observed taken={baseline}"
    )

    # Focal step: change only funct3 to BLTU; operands and is_branch stay fixed
    dut.funct3.value = funct3_bltu
    await Timer(1, unit="ns")

    observed = int(dut.taken.value)
    assert observed == 0, (
        f"BLTU with rs1_data=0x80000000, rs2_data=0x00000001, funct3=0x6, "
        f"is_branch=1: expected taken=0 (unsigned 0x80000000 > 0x00000001), "
        f"observed taken={observed}"
    )

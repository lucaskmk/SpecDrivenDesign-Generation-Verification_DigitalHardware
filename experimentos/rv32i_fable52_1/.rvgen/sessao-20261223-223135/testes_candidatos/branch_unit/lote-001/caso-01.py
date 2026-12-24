import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_branch_unit_beq_unequal_operands_not_taken(dut):
    """BEQ with differing operands and is_branch = 1 gives taken = 0."""
    rs1_data = 0xA5A5A5A5
    rs2_data = 0x5A5A5A5A
    funct3 = 0x0
    is_branch = 1
    expected = 0

    assert rs1_data != rs2_data, (
        f"test setup error: operands must differ, rs1_data=0x{rs1_data:08X}, "
        f"rs2_data=0x{rs2_data:08X}"
    )

    # Drive every input port to a fully defined value.
    dut.rs1_data.value = rs1_data
    dut.rs2_data.value = rs2_data
    dut.funct3.value = funct3
    dut.is_branch.value = is_branch

    # Purely combinational: wait a non-zero settle time before sampling.
    await Timer(1, unit="ns")

    observed = str(dut.taken.value)

    assert observed == str(expected), (
        f"branch_unit taken mismatch: rs1_data=0x{rs1_data:08X}, "
        f"rs2_data=0x{rs2_data:08X}, funct3=0x{funct3:X}, "
        f"is_branch={is_branch}, expected={expected}, observed={observed}"
    )

import cocotb
from cocotb.triggers import Timer


def reference_taken(rs1_data, rs2_data, funct3, is_branch):
    """Reference model from the branch_unit contract, independent of the DUT."""

    def to_signed(value):
        return value - (1 << 32) if value >= (1 << 31) else value

    cond = {
        0x0: rs1_data == rs2_data,
        0x1: rs1_data != rs2_data,
        0x4: to_signed(rs1_data) < to_signed(rs2_data),
        0x5: to_signed(rs1_data) >= to_signed(rs2_data),
        0x6: rs1_data < rs2_data,
        0x7: rs1_data >= rs2_data,
    }.get(funct3, False)
    return 1 if (is_branch == 1 and cond) else 0


@cocotb.test()
async def test_branch_unit_bne_differing_operands_taken(dut):
    """BNE selector with differing operands and is_branch = 1 gives taken = 1."""
    # Single representative differing operand pair.
    rs1_data = 0x00000001
    rs2_data = 0x00000002
    funct3 = 0x1  # BNE: inequality selector
    is_branch = 1

    expected = reference_taken(rs1_data, rs2_data, funct3, is_branch)
    assert expected == 1, (
        f"reference model sanity failure: rs1_data=0x{rs1_data:08X}, "
        f"rs2_data=0x{rs2_data:08X}, funct3=0x{funct3:X}, "
        f"is_branch={is_branch}, expected=1, observed={expected}"
    )

    # Drive every input port to a fully defined value.
    dut.rs1_data.value = rs1_data
    dut.rs2_data.value = rs2_data
    dut.funct3.value = funct3
    dut.is_branch.value = is_branch

    # Purely combinational: wait a non-zero settle time before sampling.
    await Timer(1, unit="ns")

    observed = str(dut.taken.value)

    # taken must be a defined logic value, never a metavalue.
    assert observed in ("0", "1"), (
        f"branch_unit taken is not a defined logic value: "
        f"rs1_data=0x{rs1_data:08X}, rs2_data=0x{rs2_data:08X}, "
        f"funct3=0x{funct3:X}, is_branch={is_branch}, "
        f"expected={expected}, observed={observed}"
    )

    assert observed == str(expected), (
        f"branch_unit taken mismatch for BNE with differing operands: "
        f"rs1_data=0x{rs1_data:08X}, rs2_data=0x{rs2_data:08X}, "
        f"funct3=0x{funct3:X}, is_branch={is_branch}, "
        f"expected={expected}, observed={observed}"
    )

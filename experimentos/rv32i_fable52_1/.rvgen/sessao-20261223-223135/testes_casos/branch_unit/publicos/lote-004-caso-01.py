import cocotb
from cocotb.triggers import Timer


def to_signed32(value):
    """Interpret a 32-bit natural as a two's-complement integer."""
    return value - (1 << 32) if value >= (1 << 31) else value


def reference_taken(rs1_data, rs2_data, funct3, is_branch):
    """Reference model from the branch_unit contract, independent of the DUT."""
    conditions = {
        0x0: rs1_data == rs2_data,
        0x1: rs1_data != rs2_data,
        0x4: to_signed32(rs1_data) < to_signed32(rs2_data),
        0x5: to_signed32(rs1_data) >= to_signed32(rs2_data),
        0x6: rs1_data < rs2_data,
        0x7: rs1_data >= rs2_data,
    }
    cond = conditions.get(funct3, False)
    return 1 if (is_branch == 1 and cond) else 0


@cocotb.test()
async def test_branch_unit_blt_signed_less_than_taken(dut):
    """BLT with negative rs1_data and small positive rs2_data gives taken = 1."""
    rs1_data = 0xFFFFFFFF  # -1 as two's complement, largest value as unsigned
    rs2_data = 0x00000001
    funct3 = 0x4  # BLT selector
    is_branch = 1

    # The vector must separate signed ordering from unsigned ordering.
    assert to_signed32(rs1_data) < to_signed32(rs2_data), (
        f"stimulus error: signed ordering must be true for "
        f"rs1_data=0x{rs1_data:08X}, rs2_data=0x{rs2_data:08X}"
    )
    assert not (rs1_data < rs2_data), (
        f"stimulus error: unsigned ordering must be false for "
        f"rs1_data=0x{rs1_data:08X}, rs2_data=0x{rs2_data:08X}"
    )

    expected = reference_taken(rs1_data, rs2_data, funct3, is_branch)
    assert expected == 1, (
        f"reference model error: expected=1 for BLT, computed={expected}"
    )

    # Drive every input port to a fully defined value.
    dut.rs1_data.value = rs1_data
    dut.rs2_data.value = rs2_data
    dut.funct3.value = funct3
    dut.is_branch.value = is_branch

    # Purely combinational: wait a non-zero settle time before sampling.
    await Timer(1, unit="ns")

    observed = str(dut.taken.value)

    context = (
        f"rs1_data=0x{rs1_data:08X}, rs2_data=0x{rs2_data:08X}, "
        f"funct3=0x{funct3:X}, is_branch={is_branch}, "
        f"expected={expected}, observed={observed}"
    )

    assert observed in ("0", "1"), (
        f"branch_unit taken is not a defined logic value: {context}"
    )
    assert int(observed) == expected, (
        f"branch_unit BLT signed less-than mismatch: {context}"
    )

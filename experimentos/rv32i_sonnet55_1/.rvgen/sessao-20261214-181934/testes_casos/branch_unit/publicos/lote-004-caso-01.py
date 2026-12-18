import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_branch_unit_beq_equal_operands_taken(dut):
    """BEQ (funct3 0x0) with is_branch = 1 and bit-identical operands gives taken = 1."""
    # Drive every input to a known value (no clock or reset on this entity).
    # Both operands carry the same distinctive non-trivial pattern (EQ class).
    equal_value = 0x12345678
    dut.rs1_data.value = equal_value
    dut.rs2_data.value = equal_value
    dut.funct3.value = 0x0  # BEQ
    dut.is_branch.value = 1

    # Wait for combinational settling before sampling.
    await Timer(1, unit="ns")

    observed = int(dut.taken.value)
    assert observed == 1, (
        f"BEQ with rs1_data=0x12345678, rs2_data=0x12345678, funct3=0x0, "
        f"is_branch=1: expected taken=1, observed taken={observed}"
    )

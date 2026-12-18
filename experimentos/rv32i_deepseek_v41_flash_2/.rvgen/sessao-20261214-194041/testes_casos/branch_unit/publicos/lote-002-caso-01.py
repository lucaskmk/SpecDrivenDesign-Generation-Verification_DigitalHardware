import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_inequality_selector_taken_on_msb_difference(dut):
    """is_branch='1' with the inequality selector (funct3="001") must give
    taken='1' when the two operands differ only in the most significant bit.

    Support witness: the equality selector (funct3="000") on the very same
    operands must give taken='0', establishing that the operands are unequal
    and that the equality selector correctly reports not-taken.
    """
    # Two operands that differ only in bit 31 (the most significant bit):
    # rs1_data has the sign bit set, rs2_data does not.
    rs1_data = 0x80000000
    rs2_data = 0x00000000

    # Drive every input to a known value before the first observation.
    dut.rs1_data.value = rs1_data
    dut.rs2_data.value = rs2_data
    dut.funct3.value = 0x0  # "000": equality selector
    dut.is_branch.value = 1
    await Timer(1, unit="ns")

    # Support witness: equality selector on unequal operands -> not taken.
    assert int(dut.taken.value) == 0, (
        f"expected taken=0 for equality selector on unequal operands "
        f"rs1_data=0x{rs1_data:08X}, rs2_data=0x{rs2_data:08X}, "
        f"got {int(dut.taken.value)}"
    )

    # Focal behavior: inequality selector on the same operands -> taken,
    # because they differ in the most significant bit.
    dut.funct3.value = 0x1  # "001": inequality selector
    await Timer(1, unit="ns")

    assert int(dut.taken.value) == 1, (
        f"expected taken=1 for inequality selector on operands differing in "
        f"the most significant bit, rs1_data=0x{rs1_data:08X}, "
        f"rs2_data=0x{rs2_data:08X}, got {int(dut.taken.value)}"
    )

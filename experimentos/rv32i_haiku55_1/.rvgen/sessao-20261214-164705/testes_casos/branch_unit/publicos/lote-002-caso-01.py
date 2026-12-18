import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_branch_unit_beq_equal_operands_nominal(dut):
    """BEQ (funct3 = 0x0) with rs1_data = rs2_data = 0x12345678.

    Nominal equality case: both operands carry the same defined, nonzero
    pattern with bit 31 clear, so this is not a sign or zero boundary.
    Bit-pattern equality holds, so taken must be '1'.
    """
    # Drive every input to a defined value before the first read.
    dut.rs1_data.value = 0x12345678
    dut.rs2_data.value = 0x12345678
    dut.funct3.value = 0x0  # BEQ

    # Purely combinational: let simulation time settle, no clock edge.
    await Timer(1, unit="ns")

    observed = int(dut.taken.value)
    expected = 0x1
    assert observed == expected, (
        f"BEQ with rs1=rs2=0x12345678: "
        f"expected taken={expected:#x}, observed taken={observed:#x}"
    )

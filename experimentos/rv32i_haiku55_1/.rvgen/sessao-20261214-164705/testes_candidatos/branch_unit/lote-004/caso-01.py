import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_branch_unit_bge_equal_operands_positive(dut):
    """BGE (funct3 = 0x5) with rs1 = rs2 = 0x00000001 (both positive, bit 31 clear, nonzero).

    Signed greater-or-equal on equal operands holds, so taken must be '1'.
    The strict signed ordering (BLT) would return '0' for the same operands,
    so this case distinguishes the non-strict BGE selector on the equality boundary.
    """
    operand_value = 0x00000001
    funct3_bge = 0x5  # 101 = BGE

    # Drive every input to a known value before the first read.
    dut.rs1_data.value = operand_value
    dut.rs2_data.value = operand_value
    dut.funct3.value = funct3_bge

    # Purely combinational: allow one settling step, no clock edge.
    await Timer(1, unit="ns")

    # Confirm the operand ports still carry the intended equal values at the sample point.
    observed_rs1 = int(dut.rs1_data.value)
    observed_rs2 = int(dut.rs2_data.value)
    assert observed_rs1 == operand_value, (
        f"rs1_data readback: expected {operand_value:#010x}, observed {observed_rs1:#010x}"
    )
    assert observed_rs2 == operand_value, (
        f"rs2_data readback: expected {operand_value:#010x}, observed {observed_rs2:#010x}"
    )

    observed = int(dut.taken.value)
    expected = 1
    assert observed == expected, (
        f"BGE (funct3={funct3_bge:#x}) with rs1=rs2={operand_value:#010x}: "
        f"expected taken={expected:#x}, observed taken={observed:#x}"
    )

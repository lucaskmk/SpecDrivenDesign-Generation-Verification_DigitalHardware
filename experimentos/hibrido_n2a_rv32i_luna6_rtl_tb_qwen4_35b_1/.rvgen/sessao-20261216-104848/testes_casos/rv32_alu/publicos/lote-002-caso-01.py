import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_equal_zero_for_unequal_operands(dut):
    # rv32_alu is purely combinational: no clock, no reset.
    # Drive every input to a known value before observing outputs.
    #
    # Focal behavior: the equal output is 0 when operand_a and
    # operand_b differ as 32-bit bit patterns, under the defined
    # ADD operation (operation = 0x0).
    dut.operand_a.value = 0x0000000F
    dut.operand_b.value = 0x00000003
    dut.operation.value = 0x0  # ADD

    # Wait for combinational propagation (no clock edge is applied).
    await Timer(1, unit="ns")

    assert int(dut.equal.value) == 0, (
        f"expected equal 0 for unequal operands "
        f"(operand_a=0x0000000F, operand_b=0x00000003), "
        f"observed {int(dut.equal.value)}"
    )

import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_sub_result(dut):
    # rv32_alu is purely combinational: no clock, no reset.
    # Drive every input to a known value and check that selecting
    # SUB (operation = 0x1) produces operand_a - operand_b modulo 2^32.
    # Use distinct operands whose subtraction has a nonzero result.
    operand_a = 0x0000000F
    operand_b = 0x00000003
    expected = (operand_a - operand_b) & 0xFFFFFFFF

    dut.operand_a.value = operand_a
    dut.operand_b.value = operand_b
    dut.operation.value = 0x1  # SUB

    # Wait for combinational propagation (no clock edge is applied).
    await Timer(1, unit="ns")

    observed = int(dut.result.value)
    assert observed == expected, (
        f"expected SUB result 0x{expected:08X}, observed 0x{observed:08X}"
    )

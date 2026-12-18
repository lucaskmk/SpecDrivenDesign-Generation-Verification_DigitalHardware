import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_alu_sub_nonwrapping(dut):
    """SUB returns operand_a - operand_b modulo 2^32 for a non-wrapping difference."""
    # SUB operation encoding is 0x1. Use distinct positive operands whose
    # difference is nonnegative and does not wrap modulo 2^32.
    operand_a = 0x00000064
    operand_b = 0x0000001F

    dut.operand_a.value = operand_a
    dut.operand_b.value = operand_b
    dut.operation.value = 0x1

    await Timer(1, unit="ns")

    observed = int(dut.result.value)
    expected = (operand_a - operand_b) % (2 ** 32)

    assert observed == expected, (
        f"SUB expected result 0x{expected:08X}, observed 0x{observed:08X}"
    )

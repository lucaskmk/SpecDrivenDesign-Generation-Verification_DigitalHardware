import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_unsupported_operation_result_is_zero(dut):
    """Unsupported operation codes must yield result == 0x00000000.

    rv32_alu is purely combinational and has no reset, so driving every
    input to a known value deterministically initializes it. This test
    samples a few representative unsupported operation codes with
    arbitrary operands and requires the 32-bit result to be zero. The
    comparison outputs are not the focal behavior here and are not
    re-checked (they already have passing witnesses).
    """
    # Arbitrary operand values; the result must be zero for unsupported
    # codes regardless of the operands.
    dut.operand_a.value = 0x81234567
    dut.operand_b.value = 0x00000003

    # Representative unsupported codes (not an exhaustive enumeration):
    # 0xA, 0xC, and 0xF.
    for op in (0xA, 0xC, 0xF):
        dut.operation.value = op
        await Timer(1, unit="ns")
        expected = 0x00000000
        observed = int(dut.result.value)
        assert observed == expected, (
            f"unsupported operation {op:#04x}: "
            f"expected result {expected:#010x}, observed {observed:#010x}"
        )

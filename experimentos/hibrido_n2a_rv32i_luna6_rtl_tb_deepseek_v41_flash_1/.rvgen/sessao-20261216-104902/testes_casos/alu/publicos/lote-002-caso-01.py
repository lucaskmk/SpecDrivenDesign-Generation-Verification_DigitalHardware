import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_alu_equal_flag(dut):
    """Equality flag: high for identical operands, low for one-bit-different operands.

    A single operation encoding is held fixed for the whole case so that the
    only factor changing between the two observations is the operand pair.
    """
    # One selected operation held fixed (ADD = "0000").
    operation = 0x0

    async def drive(operand_a, operand_b):
        dut.operand_a.value = operand_a
        dut.operand_b.value = operand_b
        dut.operation.value = operation
        await Timer(1, unit="ns")

    # Identical nonzero operand pair: equal must be high.
    identical = 0x81234567
    await drive(identical, identical)
    observed = int(dut.equal.value)
    assert observed == 1, (
        f"equal expected 1 for identical operands 0x{identical:08X}, "
        f"observed {observed}"
    )

    # Same pair with exactly one bit flipped in operand_b: equal must be low.
    one_bit_different = identical ^ 0x00000001
    await drive(identical, one_bit_different)
    observed = int(dut.equal.value)
    assert observed == 0, (
        f"equal expected 0 for operands 0x{identical:08X} and "
        f"0x{one_bit_different:08X} differing in exactly one bit, "
        f"observed {observed}"
    )

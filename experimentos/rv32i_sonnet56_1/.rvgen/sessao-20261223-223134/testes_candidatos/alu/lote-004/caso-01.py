import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def xor_combines_each_bit_position_independently(dut):
    """XOR drives the position-by-position exclusive OR of a and b on result."""
    # The top nibbles (1100 and 1010) hold all four input pairings, and the
    # pairings recur through the rest of the non-repeating operand words.
    a = 0xC5A39A6C
    b = 0xA6C5635A
    op = 0x4
    expected = 0x6366F936

    dut.a.value = a
    dut.b.value = b
    dut.alu_op.value = op
    await Timer(1, unit="ns")

    assert dut.result.value == expected, (
        f"alu_op=0x{op:X} a=0x{a:08X} b=0x{b:08X}: "
        f"expected 0x{expected:08X}, observed {dut.result.value}"
    )

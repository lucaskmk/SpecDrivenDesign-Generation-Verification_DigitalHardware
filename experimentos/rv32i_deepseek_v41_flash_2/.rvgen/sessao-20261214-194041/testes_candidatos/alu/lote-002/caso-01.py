import cocotb
from cocotb.triggers import Timer

# Defined ALU encoding for bitwise XOR (see the alu semantic contract).
XOR_OP = 0x4


@cocotb.test()
async def test_alu_xor_selection(dut):
    """XOR (alu_op=0x4) selects bitwise exclusive-or; zero tracks the result.

    The ADD path and the zero-from-result rule already have public-port
    witnesses.  This case isolates the new factor: the alu_op value selects
    which operation the ALU performs.  Only the public ports a, b, alu_op,
    result and zero are driven and observed.
    """
    # Vector 1: a fixed operand pair whose XOR is nonzero and differs from
    # every other defined operation on the same operands, so a non-ADD code
    # cannot silently alias onto ADD, OR, AND or a pass-through.
    #   XOR = 0x0FF00FF0   ADD = 0x100E100E
    #   OR  = 0x0FFF0FFF   AND = 0x000F000F
    a1 = 0x0F0F0F0F
    b1 = 0x00FF00FF
    dut.a.value = a1
    dut.b.value = b1
    dut.alu_op.value = XOR_OP
    await Timer(1, unit="ns")

    expected1 = a1 ^ b1  # 0x0FF00FF0
    observed1 = int(dut.result.value)
    assert observed1 == expected1, (
        f"XOR: expected result 0x{expected1:08X}, observed 0x{observed1:08X}"
    )
    observed_zero1 = int(dut.zero.value)
    assert observed_zero1 == 0, (
        f"XOR: expected zero 0 for nonzero result 0x{expected1:08X}, "
        f"observed {observed_zero1}"
    )

    # Vector 2: same selector, operands whose XOR is exactly 0x00000000, so
    # zero must be '1' purely because the XOR result is zero (ADD of these
    # operands would be 0x1E1E1E1E, hence zero would be '0').
    a2 = 0x0F0F0F0F
    b2 = 0x0F0F0F0F
    dut.a.value = a2
    dut.b.value = b2
    dut.alu_op.value = XOR_OP
    await Timer(1, unit="ns")

    expected2 = a2 ^ b2  # 0x00000000
    observed2 = int(dut.result.value)
    assert observed2 == expected2, (
        f"XOR: expected result 0x{expected2:08X}, observed 0x{observed2:08X}"
    )
    observed_zero2 = int(dut.zero.value)
    assert observed_zero2 == 1, (
        f"XOR: expected zero 1 for zero result 0x{expected2:08X}, "
        f"observed {observed_zero2}"
    )

import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_mulh_treats_op_b_as_signed(dut):
    """MULH of 7 by -3 returns the sign-filled high half of -21."""
    funct3 = 0x1
    op_a = 0x00000007
    op_b = 0xFFFFFFFD
    # Exact product is -21 = 0xFFFFFFFF_FFFFFFEB. An unsigned op_b would give
    # a high half of 0x00000006, and the low half would be 0xFFFFFFEB.
    expected = 0xFFFFFFFF

    dut.funct3.value = funct3
    dut.op_a.value = op_a
    dut.op_b.value = op_b
    await Timer(1, unit="ns")

    actual = int(dut.result.value)
    assert actual == expected, (
        f"funct3=0x{funct3:X} op_a=0x{op_a:08X} op_b=0x{op_b:08X}: "
        f"expected result=0x{expected:08X}, got 0x{actual:08X}"
    )

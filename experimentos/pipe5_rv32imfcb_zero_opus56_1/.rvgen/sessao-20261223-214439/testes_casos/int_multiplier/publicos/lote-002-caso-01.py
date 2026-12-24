import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_mulhu_treats_op_a_as_unsigned(dut):
    """MULHU of 0xFFFFFFFD by 0x00000007 uses the unsigned magnitude of op_a."""
    funct3 = 0x3
    op_a = 0xFFFFFFFD
    op_b = 0x00000007
    # Edge-case row E12, MULHU column. A signed op_a would give 0xFFFFFFFF,
    # and the low product half would be 0xFFFFFFEB.
    expected = 0x00000006

    dut.funct3.value = funct3
    dut.op_a.value = op_a
    dut.op_b.value = op_b
    await Timer(1, unit="ns")

    actual = int(dut.result.value)
    assert actual == expected, (
        f"MULHU funct3=0x{funct3:X} op_a=0x{op_a:08X} op_b=0x{op_b:08X}: "
        f"expected result=0x{expected:08X}, got 0x{actual:08X}"
    )

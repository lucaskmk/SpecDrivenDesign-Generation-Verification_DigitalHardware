import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_mulhsu_all_ones(dut):
    """MULHSU of 0xFFFFFFFF by 0xFFFFFFFF returns the high product half."""
    funct3 = 0x2
    op_a = 0xFFFFFFFF
    op_b = 0xFFFFFFFF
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

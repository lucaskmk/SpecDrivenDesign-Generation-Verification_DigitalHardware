import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_mul_returns_low_product_half(dut):
    """MUL returns P[31:0] and discards the nonzero upper product bits."""
    # Edge-case row E14: exact product is 0x00000001_23456780.
    funct3 = 0x0
    op_a = 0x12345678
    op_b = 0x00000010
    expected = 0x23456780
    high_half = 0x00000001

    # Stimulus sanity: the literals are the two distinct halves of the product.
    assert op_a * op_b == (high_half << 32) | expected, (
        f"bad stimulus: product of 0x{op_a:08X} and 0x{op_b:08X} is "
        f"0x{op_a * op_b:016X}, expected 0x{high_half:08X}{expected:08X}"
    )

    dut.funct3.value = funct3
    dut.op_a.value = op_a
    dut.op_b.value = op_b
    await Timer(1, unit="ns")

    actual = int(dut.result.value)
    assert actual == expected, (
        f"MUL funct3=0x{funct3:X} op_a=0x{op_a:08X} op_b=0x{op_b:08X}: "
        f"expected low half result=0x{expected:08X}, got 0x{actual:08X} "
        f"(high half of the product is 0x{high_half:08X})"
    )

import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_alu_sub_borrow_wraparound(dut):
    """Verify 32-bit modular borrow wrap-around on SUB when unsigned(a) < unsigned(b)."""
    a = 0x12340010
    b = 0x56780035
    alu_op_sub = 0x01

    dut.a.value = a
    dut.b.value = b
    dut.alu_op.value = alu_op_sub

    await Timer(1, unit="ns")

    expected = (a - b) & 0xFFFFFFFF
    modular_sum = (a + b) & 0xFFFFFFFF
    observed = int(dut.result.value)

    assert observed == expected, (
        f"SUB borrow wrap-around mismatch for a=0x{a:08X}, b=0x{b:08X}: "
        f"expected 0x{expected:08X}, got 0x{observed:08X}"
    )
    assert observed != a and observed != b and observed != modular_sum, (
        f"Non-degenerate wrap-around check failed: observed=0x{observed:08X}, "
        f"a=0x{a:08X}, b=0x{b:08X}, sum=0x{modular_sum:08X}"
    )

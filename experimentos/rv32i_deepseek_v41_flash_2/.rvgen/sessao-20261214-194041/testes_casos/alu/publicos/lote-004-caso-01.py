import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_alu_slt_signed_boundary(dut):
    """SLT must compare its operands as two's-complement signed integers.

    Sign-boundary disagreement pair: a = 0x80000000 is the most negative
    signed 32-bit value (-2**31) yet the largest unsigned value (2**31),
    while b = 0x00000001 is a small positive value. The signed ordering
    says a < b (true), whereas the unsigned ordering of the same bit
    patterns would say a > b (false). The ALU must report the signed
    answer: result = 0x00000001 and zero = '0'.
    """
    dut.a.value = 0x80000000
    dut.b.value = 0x00000001
    dut.alu_op.value = 0x2  # SLT
    await Timer(1, unit="ns")

    observed_result = int(dut.result.value)
    observed_zero = int(dut.zero.value)

    assert observed_result == 0x00000001, (
        f"SLT signed boundary: expected result 0x00000001, "
        f"observed 0x{observed_result:08X}"
    )
    assert observed_zero == 0, (
        f"SLT signed boundary: expected zero '0', observed '{observed_zero}'"
    )

import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_alu_m_mulh_high_half(dut):
    # alu_m is fully combinational: drive all inputs to known values,
    # let the result settle, then check the high 32 bits of the 64-bit product.
    # Ports used: a, b, funct3 (inputs), result (output) -- all declared.
    #
    # Operand pair matches the existing MUL witness: a=0x00000007, b=0xFFFFFFFD.
    # Full 64-bit product = 0xFFFFFFFFFFFFFFEB.
    # MULH (funct3=001) returns the high half [63:32] = 0xFFFFFFFF,
    # which differs from the MUL low half (0xFFFFFFEB), proving slice selection.
    dut.a.value = 0x00000007
    dut.b.value = 0xFFFFFFFD
    dut.funct3.value = 0x1  # MULH: high 32 bits of signed(a) * signed(b)
    await Timer(1, unit="ns")
    result = dut.result.value.integer
    assert result == 0xFFFFFFFF, (
        f"expected 0xFFFFFFFF (MULH high half), got 0x{result:08X}"
    )
    # Confirm the result is distinct from the MUL low half, validating slice selection.
    assert result != 0xFFFFFFEB, (
        f"MULH result 0x{result:08X} must differ from MUL low half 0xFFFFFFEB"
    )

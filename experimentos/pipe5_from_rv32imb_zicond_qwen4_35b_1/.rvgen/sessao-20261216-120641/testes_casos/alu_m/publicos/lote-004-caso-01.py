import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_alu_m_mulhu_unsigned_high_half(dut):
    # alu_m is fully combinational: drive all inputs to known values,
    # let the result settle, then check the focal input->output relation.
    # Ports used: a, b, funct3 (inputs), result (output) -- all declared.
    #
    # Operand pair: both operands equal and carry the most significant bit set.
    # a = b = 0xC0000000.
    #
    # Focal transaction: unsigned high-product multiply (MULHU, funct3=011).
    # Normative unsigned high half of 0xC0000000 * 0xC0000000 is 0x90000000.
    dut.a.value = 0xC0000000
    dut.b.value = 0xC0000000
    dut.funct3.value = 0x3  # MULHU: bits [63:32] of unsigned * unsigned
    await Timer(1, unit="ns")
    mulhu_result = dut.result.value.integer
    assert mulhu_result == 0x90000000, (
        f"MULHU on a=b=0xC0000000: expected 0x90000000, got 0x{mulhu_result:08X}"
    )

    # Support transaction (not counted as new coverage): signed high-product
    # multiply (MULH, funct3=001) on the identical operand pair.
    # Normative signed high half of 0xC0000000 * 0xC0000000 is 0x10000000.
    dut.funct3.value = 0x1  # MULH: bits [63:32] of signed * signed
    await Timer(1, unit="ns")
    mulh_result = dut.result.value.integer
    assert mulh_result == 0x10000000, (
        f"MULH on a=b=0xC0000000: expected 0x10000000, got 0x{mulh_result:08X}"
    )

    # The two observed words are distinct: the unsigned reading is selected by
    # the selector rather than the signed reading, and the high half is not
    # confused with the low half of the same product.
    assert mulhu_result != mulh_result, (
        f"MULHU and MULH results must differ on a=b=0xC0000000, "
        f"both observed 0x{mulhu_result:08X}"
    )

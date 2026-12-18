import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_alu_m_mulhsu_extension_polarity(dut):
    # alu_m is fully combinational and has no reset port. Drive every
    # declared input port to a known value, allow combinational settling,
    # then observe the public result port. No internal signals are used.
    #
    # Focal behavior: MULHSU (funct3=010) returns bits [63:32] of the
    # 64-bit signed product where a is sign-extended and b is zero-extended.
    #
    # Stimulus: a has the most significant bit set (0x80000000) and b is a
    # small positive value (0x00000002). With this pair the sign-extension
    # of a and the zero-extension of b produce a high-half result that is
    # distinguishable from the both-unsigned (MULHU) reading of the same
    # operands.
    #
    # Normative expected values for a=0x80000000, b=0x00000002:
    #   MUL    (000): low 32 bits of (a*b) mod 2^32          = 0x00000000
    #   MULH   (001): high32( signed(a) * signed(b) )
    #               = high32( (-2^31) * 2 ) = high32(0xFFFFFFFF00000000)
    #               = 0xFFFFFFFF
    #   MULHSU (010): high32( sext(a) * zext(b) )
    #               = high32( (-2^31) * 2 ) = 0xFFFFFFFF
    #   MULHU  (011): high32( unsigned(a) * unsigned(b) )
    #               = high32( (2^31) * 2 ) = high32(0x0000000100000000)
    #               = 0x00000001
    #
    # Because b is positive, zext(b) == sext(b), so MULHSU coincides with
    # MULH on this operand pair. The distinguishing comparison for the
    # mixed-extension polarity is against MULHU, which reads a as unsigned
    # and therefore yields a different high half.

    # Initialize all declared input ports.
    dut.a.value = 0x80000000
    dut.b.value = 0x00000002

    # Support witness: MUL (funct3=000) establishes low-half slice selection.
    dut.funct3.value = 0b000
    await Timer(1, unit="ns")
    mul = dut.result.value.integer
    assert mul == 0x00000000, (
        f"MUL: expected 0x00000000, got 0x{mul:08X}"
    )

    # Support witness: MULH (funct3=001) establishes high-half slice
    # selection and signed product formation on the same operand pair.
    dut.funct3.value = 0b001
    await Timer(1, unit="ns")
    mulh = dut.result.value.integer
    assert mulh == 0xFFFFFFFF, (
        f"MULH: expected 0xFFFFFFFF, got 0x{mulh:08X}"
    )

    # Focal: MULHSU (funct3=010) with mixed operand extension polarity.
    dut.funct3.value = 0b010
    await Timer(1, unit="ns")
    mulhsu = dut.result.value.integer
    assert mulhsu == 0xFFFFFFFF, (
        f"MULHSU: expected 0xFFFFFFFF, got 0x{mulhsu:08X}"
    )

    # Support witness: MULHU (funct3=011) establishes the both-unsigned
    # reading on the same operand pair.
    dut.funct3.value = 0b011
    await Timer(1, unit="ns")
    mulhu = dut.result.value.integer
    assert mulhu == 0x00000001, (
        f"MULHU: expected 0x00000001, got 0x{mulhu:08X}"
    )

    # Focal causal observation: the MULHSU result is distinguishable from
    # the both-unsigned (MULHU) interpretation on the same operand pair,
    # proving that a is sign-extended (not zero/unsigned-extended) in
    # MULHSU.
    assert mulhsu != mulhu, (
        "MULHSU result must differ from MULHU on the same operand pair"
    )

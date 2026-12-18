import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_alu_m_mulhsu_b_zero_extension(dut):
    # Focal causal behavior: MULHSU zero-extends operand b when forming the
    # 64-bit signed product. With a small positive 'a' and 'b' having only its
    # most significant bit set, zero-extension of b yields a high-half product
    # that is observably different from the result obtained if b were
    # sign-extended instead.
    #
    # Ports used: a, b, funct3 (inputs), result (output) -- all declared public
    # ports of entity alu_m. alu_m is fully combinational (no clock, no reset),
    # so driving every input to a known value and letting the result settle is
    # the complete initialization; there is no prior state to establish.
    #
    # Normative operand pair (TS-4 b-extension vector):
    #   a      = 0x00000002  (small positive; sign-extension is identity)
    #   b      = 0x80000000  (only the most significant bit set)
    #   funct3 = 0x2         (MULHSU: sext32(a) * zext32(b), take bits [63:32])
    #
    # Correct (b zero-extended):
    #   2 * 0x0000000080000000 = 0x0000000100000000 -> high half 0x00000001.
    # Wrong (b sign-extended):
    #   2 * 0xFFFFFFFF80000000 = 0xFFFFFFFF00000000 -> high half 0xFFFFFFFF.
    # The two outcomes are distinct, so the single observed word witnesses the
    # b-extension polarity through public ports only.
    dut.a.value = 0x00000002
    dut.b.value = 0x80000000
    dut.funct3.value = 0x2  # MULHSU selector
    await Timer(1, unit="ns")

    observed = dut.result.value.integer
    expected = 0x00000001
    sign_extended_b_result = 0xFFFFFFFF

    assert observed == expected, (
        f"MULHSU with a=0x00000002, b=0x80000000: expected high half "
        f"0x{expected:08X} (b zero-extended), got 0x{observed:08X}"
    )
    # Pin the distinguishing property explicitly: the result must NOT equal
    # what sign-extension of b would have produced.
    assert observed != sign_extended_b_result, (
        f"MULHSU result 0x{observed:08X} equals the sign-extended-b outcome "
        f"0x{sign_extended_b_result:08X}; operand b was not zero-extended"
    )

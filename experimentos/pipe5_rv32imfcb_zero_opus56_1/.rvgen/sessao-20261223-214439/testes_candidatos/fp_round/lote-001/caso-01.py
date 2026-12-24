import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_fp_round_negative_sign_exact_normal(dut):
    """Changing only sign to negative sets result[31] and keeps the other fields."""
    exp = 133
    sig = 0x491A2B0
    rm = 0x0
    expected_positive = 0x42923456
    expected_negative = 0xC2923456
    context = f"exp={exp}, sig=0x{sig:07X}, rm=0x{rm:X}"

    # Reference point: the exact normal value with a positive sign.
    dut.sign.value = 0
    dut.exp.value = exp
    dut.sig.value = sig
    dut.rm.value = rm
    await Timer(1, unit="ns")

    positive = int(dut.result.value)
    assert positive == expected_positive, (
        f"positive reference result: expected 0x{expected_positive:08X}, "
        f"observed 0x{positive:08X} (sign=0, {context})"
    )

    # Single changed factor: the sign input.
    dut.sign.value = 1
    await Timer(1, unit="ns")

    negative = int(dut.result.value)
    assert negative == expected_negative, (
        f"negative result: expected 0x{expected_negative:08X}, "
        f"observed 0x{negative:08X} (sign=1, {context})"
    )

    positive_fields = positive & 0x7FFFFFFF
    negative_fields = negative & 0x7FFFFFFF
    assert negative_fields == positive_fields, (
        f"exponent/fraction fields: expected 0x{positive_fields:08X}, "
        f"observed 0x{negative_fields:08X} after changing only sign ({context})"
    )

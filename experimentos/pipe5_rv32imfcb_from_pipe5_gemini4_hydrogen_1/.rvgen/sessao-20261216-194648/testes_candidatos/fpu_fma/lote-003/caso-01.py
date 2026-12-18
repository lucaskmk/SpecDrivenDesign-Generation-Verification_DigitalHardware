from fractions import Fraction
import cocotb
from cocotb.triggers import Timer


def _decode_normal_binary32(bits):
    sign = (bits >> 31) & 0x1
    exp_biased = (bits >> 23) & 0xFF
    frac = bits & 0x7FFFFF
    assert 0x01 <= exp_biased <= 0xFE, f"Expected normal binary32, got 0x{bits:08X}"
    significand = (0x1 << 23) | frac
    value = Fraction(significand, 1) * (Fraction(2) ** (exp_biased - 127 - 23))
    return -value if sign else value


def _expected_inexact_binary32(op, a_bits, b_bits, c_bits, rm):
    if rm >= 0x5:
        return 0x7FC00000, 0x00

    a_val = _decode_normal_binary32(a_bits)
    b_val = _decode_normal_binary32(b_bits)
    if op == 0x0:
        exact = a_val + b_val
    elif op == 0x2:
        exact = a_val * b_val
    elif op == 0x3:
        c_val = _decode_normal_binary32(c_bits)
        exact = a_val * b_val + c_val
    else:
        raise AssertionError(f"Unsupported op 0x{op:X}")

    sign = 0x1 if exact < 0 else 0x0
    mag = -exact if exact < 0 else exact
    assert Fraction(1) <= mag < Fraction(2), (
        f"Expected magnitude in [1.0, 2.0), got {mag}"
    )

    scaled = mag * (0x1 << 23)
    trunc_sig = scaled.numerator // scaled.denominator
    rem = scaled - trunc_sig
    assert Fraction(0) < rem < Fraction(1), (
        f"Expected strictly inexact residual, got {rem}"
    )

    half = Fraction(1, 2)
    lsb_odd = (trunc_sig & 0x1) == 0x1
    if rm == 0x0:
        round_up = (rem > half) or (rem == half and lsb_odd)
    elif rm == 0x1:
        round_up = False
    elif rm == 0x2:
        round_up = sign == 0x1
    elif rm == 0x3:
        round_up = sign == 0x0
    elif rm == 0x4:
        round_up = rem >= half
    else:
        raise AssertionError(f"Unsupported rm 0x{rm:X}")

    rounded_sig = trunc_sig + (0x1 if round_up else 0x0)
    assert (0x1 << 23) <= rounded_sig < (0x1 << 24), (
        f"Unexpected exponent carry in significand 0x{rounded_sig:X}"
    )

    frac_out = rounded_sig & 0x7FFFFF
    result_bits = (sign << 31) | (0x7F << 23) | frac_out
    return result_bits, 0x01


@cocotb.test()
async def test_fpu_fma_rounding_modes_inexact(dut):
    """Verify IEEE 754-2008 rounding modes (0x0..0x4) and reserved rm (0x5..0x7)."""
    cases = (
        # FADD.S (op = 0x0): exact halfway even/odd ties and below/above half-ulp
        (0x0, "fadd_even_tie_pos", 0x3F800000, 0x33800000, 0x00000000),
        (0x0, "fadd_even_tie_neg", 0xBF800000, 0xB3800000, 0x00000000),
        (0x0, "fadd_odd_tie_pos", 0x3F800001, 0x33800000, 0x00000000),
        (0x0, "fadd_odd_tie_neg", 0xBF800001, 0xB3800000, 0x00000000),
        (0x0, "fadd_below_half_pos", 0x3F800000, 0x33000000, 0x00000000),
        (0x0, "fadd_below_half_neg", 0xBF800000, 0xB3000000, 0x00000000),
        (0x0, "fadd_above_half_pos", 0x3F800000, 0x33C00000, 0x00000000),
        (0x0, "fadd_above_half_neg", 0xBF800000, 0xB3C00000, 0x00000000),
        # FMUL.S (op = 0x2): exact halfway even/odd ties and below/above half-ulp
        (0x2, "fmul_even_tie_pos", 0x3F800800, 0x3F800800, 0x00000000),
        (0x2, "fmul_even_tie_neg", 0xBF800800, 0x3F800800, 0x00000000),
        (0x2, "fmul_odd_tie_pos", 0x3F800001, 0x3FC00000, 0x00000000),
        (0x2, "fmul_odd_tie_neg", 0xBF800001, 0x3FC00000, 0x00000000),
        (0x2, "fmul_below_half_pos", 0x3F800001, 0x3F800001, 0x00000000),
        (0x2, "fmul_below_half_neg", 0xBF800001, 0x3F800001, 0x00000000),
        (0x2, "fmul_above_half_pos", 0x3F800003, 0x3FA00000, 0x00000000),
        (0x2, "fmul_above_half_neg", 0xBF800003, 0x3FA00000, 0x00000000),
        # FMADD.S (op = 0x3): exact halfway even/odd ties and below/above half-ulp
        (0x3, "fmadd_even_tie_pos", 0x3F800800, 0x3F800800, 0x3F000000),
        (0x3, "fmadd_even_tie_neg", 0xBF800800, 0x3F800800, 0xBF000000),
        (0x3, "fmadd_odd_tie_pos", 0x3F800800, 0x3F800800, 0x3F000002),
        (0x3, "fmadd_odd_tie_neg", 0xBF800800, 0x3F800800, 0xBF000002),
        (0x3, "fmadd_below_half_pos", 0x3F800800, 0x3F800400, 0x3F000000),
        (0x3, "fmadd_below_half_neg", 0xBF800800, 0x3F800400, 0xBF000000),
        (0x3, "fmadd_above_half_pos", 0x3F800C00, 0x3F800800, 0x3F000000),
        (0x3, "fmadd_above_half_neg", 0xBF800C00, 0x3F800800, 0xBF000000),
    )

    for op, label, a_bits, b_bits, c_bits in cases:
        for rm in range(0x0, 0x8):
            dut.a.value = a_bits
            dut.b.value = b_bits
            dut.c.value = c_bits
            dut.op.value = op
            dut.rm.value = rm

            await Timer(1, unit="ns")

            exp_result, exp_fflags = _expected_inexact_binary32(
                op, a_bits, b_bits, c_bits, rm
            )
            obs_result = int(dut.result.value)
            obs_fflags = int(dut.fflags.value)

            assert obs_result == exp_result, (
                f"{label} op=0x{op:X} rm=0x{rm:X} "
                f"a=0x{a_bits:08X} b=0x{b_bits:08X} c=0x{c_bits:08X}: "
                f"expected result 0x{exp_result:08X}, got 0x{obs_result:08X}"
            )
            assert obs_fflags == exp_fflags, (
                f"{label} op=0x{op:X} rm=0x{rm:X} "
                f"a=0x{a_bits:08X} b=0x{b_bits:08X} c=0x{c_bits:08X}: "
                f"expected fflags 0x{exp_fflags:02X}, got 0x{obs_fflags:02X}"
            )

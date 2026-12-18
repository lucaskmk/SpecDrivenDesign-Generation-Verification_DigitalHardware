from fractions import Fraction

import cocotb
from cocotb.triggers import Timer


def power_of_two(exponent):
    if exponent >= 0:
        return Fraction(1 << exponent, 1)
    return Fraction(1, 1 << -exponent)


def positive_finite_value(bits):
    sign = bits >> 31
    exponent = (bits >> 23) & 0xFF
    fraction = bits & 0x7FFFFF
    assert sign == 0 and exponent != 0xFF, (
        f"Expected a positive finite binary32 value, observed 0x{bits:08X}"
    )
    if exponent == 0:
        return Fraction(fraction) * power_of_two(-149)
    return Fraction((1 << 23) | fraction) * power_of_two(exponent - 150)


def positive_normal_add_rne(a_bits, b_bits):
    """Exact-rational FADD oracle for the positive normal results in this test."""
    exact = positive_finite_value(a_bits) + positive_finite_value(b_bits)
    assert exact > 0

    exponent = exact.numerator.bit_length() - exact.denominator.bit_length()
    if exact < power_of_two(exponent):
        exponent -= 1

    assert -126 <= exponent <= 127
    scaled = exact / power_of_two(exponent - 23)
    significand, remainder = divmod(scaled.numerator, scaled.denominator)
    inexact = remainder != 0

    twice_remainder = 2 * remainder
    if twice_remainder > scaled.denominator or (
        twice_remainder == scaled.denominator and significand & 1
    ):
        significand += 1

    if significand == 1 << 24:
        significand >>= 1
        exponent += 1
    assert exponent <= 127

    result = ((exponent + 127) << 23) | (significand - (1 << 23))
    flags = 0x01 if inexact else 0x00
    return result, flags


@cocotb.test()
async def test_fadd_operand1_sensitivity(dut):
    baseline_a = 0x3F800000
    changed_a = 0x3FC00000
    b = 0x40000000

    dut.operation.value = 0x00
    dut.operand1.value = baseline_a
    dut.operand2.value = b
    dut.operand3.value = 0x00000000
    dut.rounding_mode.value = 0x0

    await Timer(1, unit="ns")
    baseline_result = int(dut.result.value)
    baseline_flags = int(dut.flags.value)
    expected_result, expected_flags = positive_normal_add_rne(baseline_a, b)
    assert (baseline_result, baseline_flags) == (expected_result, expected_flags), (
        f"Baseline expected result=0x{expected_result:08X} flags=0x{expected_flags:02X}; "
        f"observed result=0x{baseline_result:08X} flags=0x{baseline_flags:02X}"
    )
    assert baseline_flags == 0x00, (
        f"Baseline expected flags=0x00; observed flags=0x{baseline_flags:02X}"
    )

    dut.operand1.value = changed_a
    await Timer(1, unit="ns")
    changed_result = int(dut.result.value)
    changed_flags = int(dut.flags.value)
    expected_result, expected_flags = positive_normal_add_rne(changed_a, b)
    assert (changed_result, changed_flags) == (expected_result, expected_flags), (
        f"Changed operand1=0x{changed_a:08X}: expected "
        f"result=0x{expected_result:08X} flags=0x{expected_flags:02X}; "
        f"observed result=0x{changed_result:08X} flags=0x{changed_flags:02X}"
    )
    assert changed_flags == 0x00, (
        f"Expected flags=0x00; observed flags=0x{changed_flags:02X}"
    )

    operand_change = (
        positive_finite_value(changed_a) - positive_finite_value(baseline_a)
    )
    result_change = (
        positive_finite_value(changed_result)
        - positive_finite_value(baseline_result)
    )
    assert result_change == operand_change, (
        f"Expected result change {operand_change}, observed {result_change}; "
        f"baseline result=0x{baseline_result:08X}, "
        f"changed result=0x{changed_result:08X}"
    )

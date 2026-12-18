from fractions import Fraction

import cocotb
from cocotb.triggers import Timer


def positive_normal_value(bits):
    """Decode a positive normal binary32 value exactly."""
    sign = bits >> 31
    exponent = (bits >> 23) & 0xFF
    fraction = bits & 0x7FFFFF
    assert sign == 0 and 0 < exponent < 0xFF, (
        f"Expected positive normal binary32; observed 0x{bits:08X}"
    )
    significand = (1 << 23) | fraction
    power = exponent - 127 - 23
    if power >= 0:
        return Fraction(significand << power)
    return Fraction(significand, 1 << -power)


def rne_positive_normal(value):
    """Round a positive rational to normal binary32 using RNE."""
    assert value > 0
    numerator, denominator = value.numerator, value.denominator
    exponent = numerator.bit_length() - denominator.bit_length()
    if exponent >= 0:
        if numerator < (denominator << exponent):
            exponent -= 1
    elif (numerator << -exponent) < denominator:
        exponent -= 1

    shift = 23 - exponent
    if shift >= 0:
        scaled = value * (1 << shift)
    else:
        scaled = value / (1 << -shift)

    significand, remainder = divmod(scaled.numerator, scaled.denominator)
    if (2 * remainder > scaled.denominator or
            (2 * remainder == scaled.denominator and significand & 1)):
        significand += 1
    if significand == (1 << 24):
        significand >>= 1
        exponent += 1

    assert -126 <= exponent <= 127, "Oracle is limited to normal results"
    bits = ((exponent + 127) << 23) | (significand & 0x7FFFFF)
    flags = 0x01 if remainder else 0x00
    return bits, flags


@cocotb.test()
async def test_fadd_operand2_sensitivity(dut):
    operand1 = 0x3FC00000
    operand2_baseline = 0x40100000
    operand2_changed = 0x40700000

    dut.operation.value = 0x00
    dut.operand1.value = operand1
    dut.operand2.value = operand2_baseline
    dut.operand3.value = 0x3F000000
    dut.rounding_mode.value = 0x0

    observed_results = []
    for index, operand2 in enumerate((operand2_baseline, operand2_changed)):
        if index:
            dut.operand2.value = operand2
        await Timer(1, unit="ns")

        exact_sum = positive_normal_value(operand1) + positive_normal_value(operand2)
        expected_result, expected_flags = rne_positive_normal(exact_sum)
        assert expected_flags == 0x00, "Test inputs must produce exact results"

        result = int(dut.result.value)
        flags = int(dut.flags.value)
        assert (result, flags) == (expected_result, expected_flags), (
            f"operand2=0x{operand2:08X}: expected result=0x{expected_result:08X} "
            f"flags=0x{expected_flags:02X}; observed result=0x{result:08X} "
            f"flags=0x{flags:02X}"
        )
        observed_results.append(result)

    result_difference = (
        positive_normal_value(observed_results[1])
        - positive_normal_value(observed_results[0])
    )
    operand_difference = (
        positive_normal_value(operand2_changed)
        - positive_normal_value(operand2_baseline)
    )
    assert result_difference == operand_difference, (
        f"Expected result difference {operand_difference}; "
        f"observed {result_difference}"
    )

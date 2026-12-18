from fractions import Fraction

import cocotb
from cocotb.triggers import Timer


def positive_normal_value(bits):
    exponent = (bits >> 23) & 0xFF
    fraction = bits & 0x7FFFFF
    assert bits >> 31 == 0 and 1 <= exponent <= 254
    significand = Fraction((1 << 23) | fraction, 1 << 23)
    power = exponent - 127
    return significand * (1 << power) if power >= 0 else significand / (1 << -power)


def exact_positive_normal_bits(value):
    assert value > 0
    exponent = 0
    normalized = value
    while normalized >= 2:
        normalized /= 2
        exponent += 1
    while normalized < 1:
        normalized *= 2
        exponent -= 1
    assert -126 <= exponent <= 127
    significand = normalized * (1 << 23)
    assert significand.denominator == 1, "Sum must be exactly representable"
    return ((exponent + 127) << 23) | (int(significand) - (1 << 23))


@cocotb.test()
async def test_fadd_ignores_finite_operand3(dut):
    operand1 = 0x3FC00000
    operand2 = 0x40100000
    expected_result = exact_positive_normal_bits(
        positive_normal_value(operand1) + positive_normal_value(operand2)
    )
    expected_flags = 0x00

    dut.operation.value = 0x00
    dut.operand1.value = operand1
    dut.operand2.value = operand2
    dut.operand3.value = 0x3E800000
    dut.rounding_mode.value = 0x0
    await Timer(1, unit="ns")

    baseline_result = int(dut.result.value)
    baseline_flags = int(dut.flags.value)
    assert (baseline_result, baseline_flags) == (expected_result, expected_flags), (
        f"Baseline expected result=0x{expected_result:08X} flags=0x{expected_flags:02X}; "
        f"observed result=0x{baseline_result:08X} flags=0x{baseline_flags:02X}"
    )

    dut.operand3.value = 0xC0A00000
    await Timer(1, unit="ns")

    witness_result = int(dut.result.value)
    witness_flags = int(dut.flags.value)
    assert (witness_result, witness_flags) == (expected_result, expected_flags), (
        f"Witness expected result=0x{expected_result:08X} flags=0x{expected_flags:02X}; "
        f"observed result=0x{witness_result:08X} flags=0x{witness_flags:02X}"
    )
    assert (witness_result, witness_flags) == (baseline_result, baseline_flags), (
        f"Expected unchanged result=0x{baseline_result:08X} flags=0x{baseline_flags:02X}; "
        f"observed result=0x{witness_result:08X} flags=0x{witness_flags:02X}"
    )

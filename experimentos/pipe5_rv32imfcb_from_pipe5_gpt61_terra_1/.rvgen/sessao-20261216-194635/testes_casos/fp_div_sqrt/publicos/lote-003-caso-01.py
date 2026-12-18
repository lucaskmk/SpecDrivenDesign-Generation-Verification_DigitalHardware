from fractions import Fraction

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, RisingEdge, Timer


def positive_normal_value(bits):
    exponent = (bits >> 23) & 0xFF
    significand = (1 << 23) | (bits & 0x7FFFFF)
    assert bits >> 31 == 0 and 1 <= exponent <= 254

    shift = exponent - 150
    if shift >= 0:
        return Fraction(significand << shift, 1)
    return Fraction(significand, 1 << -shift)


def divide_positive_normal_rne(dividend, divisor):
    """Exact rational oracle for a positive, normal binary32 quotient."""
    value = positive_normal_value(dividend) / positive_normal_value(divisor)
    numerator, denominator = value.numerator, value.denominator

    exponent = numerator.bit_length() - denominator.bit_length()
    if exponent >= 0:
        if numerator < denominator << exponent:
            exponent -= 1
    elif numerator << -exponent < denominator:
        exponent -= 1

    shift = 23 - exponent
    if shift >= 0:
        scaled_numerator = numerator << shift
        scaled_denominator = denominator
    else:
        scaled_numerator = numerator
        scaled_denominator = denominator << -shift

    significand, remainder = divmod(scaled_numerator, scaled_denominator)
    twice_remainder = 2 * remainder
    if twice_remainder > scaled_denominator or (
        twice_remainder == scaled_denominator and significand & 1
    ):
        significand += 1

    if significand == 1 << 24:
        significand >>= 1
        exponent += 1

    assert -126 <= exponent <= 127
    result = ((exponent + 127) << 23) | (significand & 0x7FFFFF)
    flags = 0x01 if remainder else 0x00
    return result, flags


@cocotb.test()
async def accepted_division_completes(dut):
    dividend = 0x3F800000
    divisor = 0x40400000
    expected_result, expected_flags = divide_positive_normal_rne(
        dividend, divisor
    )

    dut.clk.value = 0
    dut.rst.value = 0
    dut.start.value = 0
    dut.consume.value = 0
    dut.operation.value = 0x0C
    dut.operand1.value = dividend
    dut.operand2.value = divisor
    dut.rounding_mode.value = 0x0

    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    await FallingEdge(dut.clk)
    dut.rst.value = 1
    await Timer(1, unit="ns")

    reset_state = (
        int(dut.ready.value),
        int(dut.busy.value),
        int(dut.done.value),
    )
    assert reset_state == (1, 0, 0), (
        f"Expected reset state (1, 0, 0), observed {reset_state}"
    )
    observed_result = int(dut.result.value)
    observed_flags = int(dut.flags.value)
    assert observed_result == 0x00000000, (
        f"Expected reset result 0x00000000, observed 0x{observed_result:08X}"
    )
    assert observed_flags == 0x00, (
        f"Expected reset flags 0x00, observed 0x{observed_flags:02X}"
    )

    dut.rst.value = 0
    dut.start.value = 1
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    state = (int(dut.ready.value), int(dut.busy.value), int(dut.done.value))
    assert state == (0, 1, 0), (
        f"Expected accepted-request state (0, 1, 0), observed {state}"
    )
    dut.start.value = 0

    for edge in range(1, 257):
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")
        state = (
            int(dut.ready.value),
            int(dut.busy.value),
            int(dut.done.value),
        )
        assert state in ((0, 1, 0), (0, 0, 1)), (
            f"Expected busy or done state at edge {edge}, observed {state}"
        )
        if state == (0, 0, 1):
            observed_result = int(dut.result.value)
            observed_flags = int(dut.flags.value)
            assert observed_result == expected_result, (
                f"Expected result 0x{expected_result:08X}, "
                f"observed 0x{observed_result:08X}"
            )
            assert observed_flags == expected_flags, (
                f"Expected flags 0x{expected_flags:02X}, "
                f"observed 0x{observed_flags:02X}"
            )
            break
    else:
        assert False, "Expected completion within 256 edges; observed busy"

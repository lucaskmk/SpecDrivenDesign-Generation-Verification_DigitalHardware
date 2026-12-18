import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, RisingEdge, Timer
from fractions import Fraction


def positive_binary32_value(bits):
    exponent = (bits >> 23) & 0xFF
    fraction = bits & 0x7FFFFF
    if exponent == 0:
        return Fraction(fraction, 1 << 149)
    significand = (1 << 23) | fraction
    return Fraction(significand) * Fraction(2) ** (exponent - 150)


def sqrt_rne_oracle(radicand_bits):
    """Return binary32 bits and flags using exact rational comparisons."""
    radicand = positive_binary32_value(radicand_bits)
    low, high = 0x00000000, 0x7F7FFFFF

    while low <= high:
        middle = (low + high) // 2
        value = positive_binary32_value(middle)
        square = value * value
        if square == radicand:
            return middle, 0x00
        if square < radicand:
            low = middle + 1
        else:
            high = middle - 1

    lower, upper = high, low
    midpoint = (
        positive_binary32_value(lower) + positive_binary32_value(upper)
    ) / 2
    midpoint_square = midpoint * midpoint
    if radicand < midpoint_square:
        rounded = lower
    elif radicand > midpoint_square:
        rounded = upper
    else:
        rounded = lower if (lower & 1) == 0 else upper

    flags = 0x01  # NX
    if (rounded & 0x7F800000) == 0:
        flags |= 0x02  # UF: tiny after rounding and inexact
    return rounded, flags


def check_handshake(dut, expected):
    observed = (
        int(dut.ready.value),
        int(dut.busy.value),
        int(dut.done.value),
    )
    assert observed == expected, (
        f"Expected (ready, busy, done)={expected}, observed {observed}"
    )


@cocotb.test()
async def sqrt_operation_selects_exact_result(dut):
    # sqrt(9.0) is 3.0; dividing these operands gives 4.5.
    radicand = 0x41100000
    divisor = 0x40000000
    division_result = 0x40900000
    expected_result, expected_flags = sqrt_rne_oracle(radicand)

    dut.clk.value = 0
    dut.rst.value = 1
    dut.start.value = 0
    dut.consume.value = 0
    dut.operation.value = 0x2C
    dut.operand1.value = radicand
    dut.operand2.value = divisor
    dut.rounding_mode.value = 0x0

    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    await Timer(1, unit="ns")
    check_handshake(dut, (1, 0, 0))

    await FallingEdge(dut.clk)
    dut.rst.value = 0
    dut.start.value = 1
    await Timer(1, unit="ns")
    check_handshake(dut, (1, 0, 0))

    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    check_handshake(dut, (0, 1, 0))
    dut.start.value = 0

    for _ in range(256):
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")
        if int(dut.done.value):
            check_handshake(dut, (0, 0, 1))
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
            assert observed_result != division_result, (
                f"Expected result distinct from division result "
                f"0x{division_result:08X}, observed 0x{observed_result:08X}"
            )
            return
        check_handshake(dut, (0, 1, 0))

    assert False, "Expected completion within 256 rising edges; observed none"

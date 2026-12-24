from fractions import Fraction

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, RisingEdge, Timer


def decode_positive_normal(bits):
    """Return the exact value of a positive normal binary32 word."""
    exponent = (bits >> 23) & 0xFF
    assert (bits >> 31) == 0 and 1 <= exponent <= 254, f"not a positive normal: 0x{bits:08X}"
    significand = (1 << 23) | (bits & 0x7FFFFF)
    return Fraction(significand) * Fraction(2) ** (exponent - 127 - 23)


def reference_quotient(a_bits, b_bits):
    """Exact (exp, mant) of a / b for positive normal operands."""
    quotient = decode_positive_normal(a_bits) / decode_positive_normal(b_bits)

    exponent = 0
    while quotient >= Fraction(2) ** (exponent + 1):
        exponent += 1
    while quotient < Fraction(2) ** exponent:
        exponent -= 1

    scaled = quotient * Fraction(2) ** (25 - exponent)
    truncated = scaled.numerator // scaled.denominator
    sticky = 0 if scaled.denominator == 1 else 1
    return exponent + 127, 2 * truncated + sticky


@cocotb.test()
async def test_fdiv_inexact_quotient_sets_sticky_and_packs_quotient(dut):
    """FDIV.S of a non-terminating quotient packs truncated bits plus sticky."""
    operand_a = 0x41500000  # 13.0, significand 1.625
    operand_b = 0x40300000  # 2.75, significand 1.375
    expected_exp, expected_mant = reference_quotient(operand_a, operand_b)
    assert expected_mant & 1 == 1, "stimulus must produce an inexact quotient"

    dut.clk.value = 0
    dut.rst.value = 1
    dut.start.value = 0
    dut.fp_op.value = 0x07
    dut.a.value = operand_a
    dut.b.value = operand_b
    await Timer(1, unit="ns")

    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    await FallingEdge(dut.clk)
    await FallingEdge(dut.clk)
    dut.rst.value = 0

    await FallingEdge(dut.clk)
    observed = (int(dut.busy.value), int(dut.done.value))
    assert observed == (0, 0), f"idle: expected (busy, done) = (0, 0), observed {observed}"
    dut.start.value = 1

    # The first rising edge below is the acceptance edge E0 (latency 0).
    latency = None
    for edge in range(81):
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")
        if int(dut.done.value) == 1:
            latency = edge
            break
        busy = int(dut.busy.value)
        assert busy == 1, f"computing, edge {edge}: expected busy = 1, observed {busy}"
        if edge == 0:
            await FallingEdge(dut.clk)
            dut.start.value = 0

    assert latency is not None, "timeout: expected done = 1 within 80 cycles, observed none"
    assert 26 <= latency <= 80, f"numeric latency: expected 26..80, observed {latency}"

    # All observations below belong to the single completion cycle.
    busy = int(dut.busy.value)
    sign = int(dut.sign.value)
    exp_raw = int(dut.exp.value) & 0xFFF
    exp = exp_raw - 0x1000 if exp_raw & 0x800 else exp_raw
    mant = int(dut.mant.value)
    special = int(dut.special.value)
    special_result = int(dut.special_result.value)
    special_flags = int(dut.special_flags.value)

    assert busy == 0, f"completion: expected busy = 0, observed {busy}"
    assert mant & 1 == 1, f"sticky mant(0): expected 1, observed mant = 0x{mant:07X}"
    assert mant == expected_mant, f"mant: expected 0x{expected_mant:07X}, observed 0x{mant:07X}"
    assert sign == 0, f"sign: expected 0, observed {sign}"
    assert exp == expected_exp, f"exp: expected {expected_exp}, observed {exp}"
    assert special == 0, f"special: expected 0, observed {special}"
    assert special_result == 0, (
        f"special_result: expected 0x00000000, observed 0x{special_result:08X}"
    )
    assert special_flags == 0, f"special_flags: expected 0x00, observed 0x{special_flags:02X}"

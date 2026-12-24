from fractions import Fraction

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, RisingEdge, Timer


FDIV_S = 0x07
MIN_LATENCY = 26
MAX_LATENCY = 80


def decode_positive_normal(word):
    """Exact rational value of a positive normal binary32 word."""
    exponent = (word >> 23) & 0xFF
    fraction = word & 0x7FFFFF
    assert (word >> 31) == 0 and 1 <= exponent <= 254, (
        f"helper expects a positive normal operand, observed 0x{word:08X}"
    )
    return Fraction(0x800000 + fraction) * Fraction(2) ** (exponent - 150)


def reference_fdiv(a_word, b_word):
    """Expected outputs for the division of two positive normal operands."""
    quotient = decode_positive_normal(a_word) / decode_positive_normal(b_word)

    exponent = 0
    while quotient >= Fraction(2) ** (exponent + 1):
        exponent += 1
    while quotient < Fraction(2) ** exponent:
        exponent -= 1

    scaled = quotient * Fraction(2) ** (25 - exponent)
    truncated = scaled.numerator // scaled.denominator
    sticky = 0 if scaled.denominator == 1 else 1

    return {
        "sign": 0,
        "exp": exponent + 127,
        "mant": 2 * truncated + sticky,
        "special": 0,
        "special_result": 0x00000000,
        "special_flags": 0x00,
    }


def read_handshake(dut):
    return int(dut.busy.value), int(dut.done.value)


def read_results(dut):
    raw_exp = int(dut.exp.value)
    signed_exp = raw_exp - 0x1000 if raw_exp & 0x800 else raw_exp
    return {
        "sign": int(dut.sign.value),
        "exp": signed_exp,
        "mant": int(dut.mant.value),
        "special": int(dut.special.value),
        "special_result": int(dut.special_result.value),
        "special_flags": int(dut.special_flags.value),
    }


def format_results(results):
    return (
        f"sign={results['sign']}, exp={results['exp']}, "
        f"mant=0x{results['mant']:07X}, special={results['special']}, "
        f"special_result=0x{results['special_result']:08X}, "
        f"special_flags=0x{results['special_flags']:02X}"
    )


@cocotb.test()
async def test_fdiv_exact_quotient_completes_with_handshake(dut):
    """An exact FDIV.S is accepted from idle and completes with a numeric result."""
    operand = 0x40400000  # 3.0, divided by itself
    expected = reference_fdiv(operand, operand)

    # Known initial state under asynchronous reset.
    dut.clk.value = 0
    dut.rst.value = 1
    dut.start.value = 0
    dut.fp_op.value = FDIV_S
    dut.a.value = operand
    dut.b.value = operand
    await Timer(1, unit="ns")

    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    # Release reset away from the rising edge and leave the unit idle.
    await FallingEdge(dut.clk)
    dut.rst.value = 0
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    # Present the request in an idle cycle.
    await FallingEdge(dut.clk)
    dut.start.value = 1
    await Timer(1, unit="ns")
    observed = read_handshake(dut)
    assert observed == (0, 0), (
        f"request presented: expected (busy, done) = (0, 0), observed {observed}"
    )

    # E0: the request is accepted.
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    observed = read_handshake(dut)
    assert observed == (1, 0), (
        f"after acceptance: expected (busy, done) = (1, 0), observed {observed}"
    )

    # Withdraw the request; fp_op, a and b stay stable.
    await FallingEdge(dut.clk)
    dut.start.value = 0

    latency = None
    for edge in range(1, MAX_LATENCY + 1):
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")
        observed = read_handshake(dut)
        if observed[1] == 1:
            latency = edge
            break
        assert observed == (1, 0), (
            f"computing, edge E{edge}: expected (busy, done) = (1, 0), "
            f"observed {observed}"
        )

    assert latency is not None, (
        f"timeout: expected done = 1 within {MAX_LATENCY} cycles, observed done = 0"
    )
    assert MIN_LATENCY <= latency <= MAX_LATENCY, (
        f"latency: expected {MIN_LATENCY} <= N <= {MAX_LATENCY}, observed N = {latency}"
    )

    # Completion cycle.
    observed = read_handshake(dut)
    assert observed == (0, 1), (
        f"completion: expected (busy, done) = (0, 1), observed {observed}"
    )
    results = read_results(dut)
    assert results == expected, (
        f"completion: expected {format_results(expected)}; "
        f"observed {format_results(results)}"
    )

    # The following cycle returns to idle.
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    observed = read_handshake(dut)
    assert observed == (0, 0), (
        f"after completion: expected (busy, done) = (0, 0), observed {observed}"
    )

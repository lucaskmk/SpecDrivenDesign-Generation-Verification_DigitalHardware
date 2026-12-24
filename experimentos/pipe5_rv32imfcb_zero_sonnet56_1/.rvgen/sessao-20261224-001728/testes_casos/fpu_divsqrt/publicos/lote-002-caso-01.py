import math
from fractions import Fraction

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, RisingEdge, Timer


@cocotb.test()
async def test_sqrt_opcode_returns_square_root_of_a(dut):
    """FSQRT.S request completes with the numeric square root of operand a."""
    op_fsqrt = 0x08
    operand_a = 0x41100000  # 9.0, positive normal perfect square
    operand_b = 0x40000000  # 2.0, a / b would differ in exponent and mantissa
    min_latency = 26
    max_latency = 80

    def sqrt_reference(bits):
        """Exact numeric reference for the square root of a positive normal value."""
        exp_field = (bits >> 23) & 0xFF
        significand = (bits & 0x7FFFFF) | 0x800000
        value = Fraction(significand) * Fraction(2) ** (exp_field - 150)

        exponent = 0
        while value >= Fraction(4) ** (exponent + 1):
            exponent += 1
        while value < Fraction(4) ** exponent:
            exponent -= 1

        scaled = value * Fraction(4) ** (25 - exponent)
        assert scaled.denominator == 1, f"reference: radicand {scaled} is not an integer"
        root = math.isqrt(scaled.numerator)
        sticky = int(root * root != scaled.numerator)
        return exponent + 127, 2 * root + sticky

    def handshake():
        return int(dut.busy.value), int(dut.done.value)

    expected_exp, expected_mant = sqrt_reference(operand_a)

    # Support: asynchronous reset, then clock start and synchronous-safe release.
    dut.clk.value = 0
    dut.rst.value = 1
    dut.start.value = 0
    dut.fp_op.value = op_fsqrt
    dut.a.value = operand_a
    dut.b.value = operand_b
    await Timer(1, unit="ns")

    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    await RisingEdge(dut.clk)
    await FallingEdge(dut.clk)
    dut.rst.value = 0
    await FallingEdge(dut.clk)

    assert handshake() == (0, 0), (
        f"before request: expected (busy, done) = (0, 0), observed {handshake()}"
    )

    # Present the request away from the rising edge; inputs then stay stable.
    dut.start.value = 1
    await RisingEdge(dut.clk)  # E0: acceptance edge
    await Timer(1, unit="ns")
    assert handshake() == (1, 0), (
        f"after acceptance: expected (busy, done) = (1, 0), observed {handshake()}"
    )

    latency = None
    for cycle in range(1, max_latency + 1):
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")
        if int(dut.done.value) == 1:
            latency = cycle
            break
        assert handshake() == (1, 0), (
            f"computing, cycle {cycle}: expected (busy, done) = (1, 0), "
            f"observed {handshake()}"
        )

    assert latency is not None, (
        f"timeout: expected done within {max_latency} cycles, observed none"
    )
    assert latency >= min_latency, (
        f"latency: expected between {min_latency} and {max_latency} cycles, "
        f"observed {latency}"
    )
    assert handshake() == (0, 1), (
        f"completion: expected (busy, done) = (0, 1), observed {handshake()}"
    )

    # Completion cycle: check all six result outputs.
    raw_exp = int(dut.exp.value)
    observed_exp = raw_exp - 0x1000 if raw_exp & 0x800 else raw_exp

    observed_sign = int(dut.sign.value)
    assert observed_sign == 0, f"sign: expected 0, observed {observed_sign}"
    assert observed_exp == expected_exp, (
        f"exp: expected {expected_exp}, observed {observed_exp}"
    )
    observed_mant = int(dut.mant.value)
    assert observed_mant == expected_mant, (
        f"mant: expected 0x{expected_mant:07X}, observed 0x{observed_mant:07X}"
    )
    observed_special = int(dut.special.value)
    assert observed_special == 0, f"special: expected 0, observed {observed_special}"
    observed_result = int(dut.special_result.value)
    assert observed_result == 0x00000000, (
        f"special_result: expected 0x00000000, observed 0x{observed_result:08X}"
    )
    observed_flags = int(dut.special_flags.value)
    assert observed_flags == 0x00, (
        f"special_flags: expected 0x00, observed 0x{observed_flags:02X}"
    )

    # start is ignored at E_(N+1), so the unit must be idle after that edge.
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    assert handshake() == (0, 0), (
        f"after completion: expected (busy, done) = (0, 0), observed {handshake()}"
    )
    dut.start.value = 0

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer

MASK32 = 0xFFFFFFFF
FUNCT3_DIV = 0x4
TIMEOUT_CYCLES = 40
MAX_LATENCY = 36


def to_signed32(value):
    value &= MASK32
    return value - (1 << 32) if value & 0x80000000 else value


def ref_div_signed_trunc(a, b):
    """Reference model: RISC-V DIV (signed quotient truncated toward zero)."""
    a &= MASK32
    b &= MASK32
    if b == 0:
        return MASK32
    if a == 0x80000000 and b == MASK32:
        return 0x80000000
    sa = to_signed32(a)
    sb = to_signed32(b)
    magnitude = abs(sa) // abs(sb)
    quotient = -magnitude if (sa < 0) != (sb < 0) else magnitude
    return quotient & MASK32


def ref_rem_signed(a, b):
    """Reference model: RISC-V REM (remainder takes the dividend sign)."""
    sa = to_signed32(a)
    sb = to_signed32(b)
    magnitude = abs(sa) % abs(sb)
    remainder = -magnitude if sa < 0 else magnitude
    return remainder & MASK32


def value_is_resolved(value):
    """True when every bit of a cocotb value is 0 or 1.

    Works for both scalar `Logic` (std_logic) and `LogicArray`
    (std_logic_vector) values in cocotb 2, since both render as a string of
    logic characters.
    """
    text = str(value)
    return len(text) > 0 and all(ch in "01" for ch in text)


def read_bit(signal, name, when):
    value = signal.value
    assert value_is_resolved(value), (
        f"{name} must be resolved {when}: expected 0 or 1, observed {value}"
    )
    return int(value)


@cocotb.test()
async def test_divider_div_negative_dividend_truncates_toward_zero(dut):
    """DIV with a negative dividend and positive divisor returns the signed
    quotient truncated toward zero, delivered in the single done cycle."""
    a_val = 0xFFFFFFF9  # -7
    b_val = 0x00000002  # +2

    expected = ref_div_signed_trunc(a_val, b_val)
    unsigned_quotient = (a_val // b_val) & MASK32
    floored_quotient = (to_signed32(a_val) // to_signed32(b_val)) & MASK32
    signed_remainder = ref_rem_signed(a_val, b_val)
    unsigned_remainder = (a_val % b_val) & MASK32

    # Sanity of the stimulus: the expected value must discriminate the focal
    # behavior from every plausible wrong interpretation.
    assert expected == 0xFFFFFFFD, (
        f"reference model self-check: expected 0xFFFFFFFD, observed 0x{expected:08X}"
    )
    wrong_values = {
        "unsigned quotient": unsigned_quotient,
        "floored signed quotient": floored_quotient,
        "signed remainder": signed_remainder,
        "unsigned remainder": unsigned_remainder,
    }
    for label, wrong in wrong_values.items():
        assert wrong != expected, (
            f"stimulus self-check: {label} 0x{wrong:08X} must differ from "
            f"expected DIV result 0x{expected:08X}"
        )

    # Single clock for the DUT.
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    # Drive every input to a known value.
    dut.rst.value = 0
    dut.flush.value = 0
    dut.start.value = 0
    dut.funct3.value = FUNCT3_DIV & 0x7
    dut.a.value = a_val & MASK32
    dut.b.value = b_val & MASK32

    # Asynchronous reset, released away from a clock edge.
    dut.rst.value = 1
    await Timer(3, unit="ns")
    busy = read_bit(dut.busy, "busy", "during reset")
    done = read_bit(dut.done, "done", "during reset")
    assert (busy, done) == (0, 0), (
        f"reset must leave divider idle: expected busy=0 done=0, "
        f"observed busy={busy} done={done}"
    )
    dut.rst.value = 0

    # One idle edge with start low.
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    busy = read_bit(dut.busy, "busy", "after idle edge")
    done = read_bit(dut.done, "done", "after idle edge")
    assert (busy, done) == (0, 0), (
        f"idle edge with start=0: expected busy=0 done=0, "
        f"observed busy={busy} done={done}"
    )

    # Single-edge start pulse: acceptance edge E0.
    dut.start.value = 1
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    dut.start.value = 0

    busy = read_bit(dut.busy, "busy", "after acceptance edge")
    done = read_bit(dut.done, "done", "after acceptance edge")
    assert busy == 1, (
        f"after acceptance edge: expected busy=1, observed busy={busy}"
    )
    assert done == 0, (
        f"after acceptance edge: expected done=0, observed done={done}"
    )

    # Bounded wait for done; operands and selector stay stable.
    latency = None
    for n in range(1, TIMEOUT_CYCLES + 1):
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")
        busy = read_bit(dut.busy, "busy", f"after edge E{n}")
        done = read_bit(dut.done, "done", f"after edge E{n}")
        if done == 1:
            latency = n
            assert busy == 0, (
                f"done cycle (N={n}): expected busy=0, observed busy={busy}"
            )
            break
        assert busy == 1, (
            f"cycle {n} before done: expected busy=1, observed busy={busy}"
        )

    assert latency is not None, (
        f"expected done within {TIMEOUT_CYCLES} cycles of acceptance, "
        f"observed no done pulse"
    )
    assert 1 <= latency <= MAX_LATENCY, (
        f"latency N expected in range 1..{MAX_LATENCY}, observed N={latency}"
    )

    # Result is sampled only in the done cycle.
    result_value = dut.result.value
    assert value_is_resolved(result_value), (
        f"result in done cycle must be fully resolved: expected 0x{expected:08X}, "
        f"observed {result_value}"
    )
    result = int(result_value)
    assert result == expected, (
        f"DIV 0x{a_val:08X} / 0x{b_val:08X}: expected signed truncated quotient "
        f"0x{expected:08X}, observed 0x{result:08X}"
    )
    assert result != unsigned_quotient, (
        f"result must not be the unsigned quotient: expected 0x{expected:08X}, "
        f"observed 0x{result:08X}"
    )
    assert result != floored_quotient, (
        f"result must not be the floored signed quotient: expected 0x{expected:08X}, "
        f"observed 0x{result:08X}"
    )
    assert result != signed_remainder and result != unsigned_remainder, (
        f"result must not be a remainder: expected 0x{expected:08X}, "
        f"observed 0x{result:08X}"
    )

    # Cycle after done: both done and busy are low.
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    busy = read_bit(dut.busy, "busy", "on the cycle after done")
    done = read_bit(dut.done, "done", "on the cycle after done")
    assert done == 0, (
        f"cycle after done: expected done=0 (one-cycle pulse), observed done={done}"
    )
    assert busy == 0, (
        f"cycle after done: expected busy=0, observed busy={busy}"
    )

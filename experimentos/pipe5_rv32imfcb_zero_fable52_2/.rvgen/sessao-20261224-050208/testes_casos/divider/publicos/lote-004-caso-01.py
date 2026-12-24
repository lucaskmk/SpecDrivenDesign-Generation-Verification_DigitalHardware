import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer

MASK32 = 0xFFFFFFFF

FUNCT3_DIV = 0x4
FUNCT3_DIVU = 0x5
FUNCT3_REM = 0x6
FUNCT3_REMU = 0x7

MAX_LATENCY = 36
DONE_TIMEOUT_CYCLES = 40


def to_signed32(value):
    value &= MASK32
    return value - (1 << 32) if value & 0x80000000 else value


def trunc_div(x, y):
    """Integer division truncated toward zero (y must be non-zero)."""
    q = abs(x) // abs(y)
    return -q if (x < 0) != (y < 0) else q


def ref_divider(funct3, a, b):
    """Reference model: special cases first, then truncating division."""
    a &= MASK32
    b &= MASK32
    op = funct3 & 0x3
    is_rem = (op & 0x2) != 0
    is_unsigned = (op & 0x1) != 0
    if b == 0:
        return a if is_rem else MASK32
    if is_unsigned:
        return (a % b) if is_rem else (a // b)
    if a == 0x80000000 and b == MASK32:
        return 0x00000000 if is_rem else 0x80000000
    sa = to_signed32(a)
    sb = to_signed32(b)
    q = trunc_div(sa, sb)
    r = sa - sb * q
    return (r if is_rem else q) & MASK32


def read_bit(signal, name, context):
    value = signal.value
    assert value.is_resolvable, (
        f"{name} must be resolved {context}: expected 0 or 1, observed {value}"
    )
    return int(value)


@cocotb.test()
async def test_divider_rem_negative_dividend_positive_divisor(dut):
    """REM with a=-7, b=+2 delivers the signed remainder -1 in the single done cycle."""
    a_val = 0xFFFFFFF9  # -7
    b_val = 0x00000002  # +2

    # Reference values for the same operand pair under all four selectors.
    exp_rem = ref_divider(FUNCT3_REM, a_val, b_val)
    exp_div = ref_divider(FUNCT3_DIV, a_val, b_val)
    exp_remu = ref_divider(FUNCT3_REMU, a_val, b_val)
    exp_divu = ref_divider(FUNCT3_DIVU, a_val, b_val)
    refs = [exp_rem, exp_div, exp_remu, exp_divu]
    assert len(set(refs)) == 4, (
        "reference results must be pairwise distinct: "
        + ", ".join(f"0x{v:08X}" for v in refs)
    )
    assert exp_rem == 0xFFFFFFFF, (
        f"reference signed remainder: expected 0xFFFFFFFF, observed 0x{exp_rem:08X}"
    )
    assert to_signed32(exp_rem) < 0 and abs(to_signed32(exp_rem)) < to_signed32(b_val), (
        f"reference remainder must be negative with magnitude below the divisor, "
        f"observed {to_signed32(exp_rem)}"
    )

    # ---- Support: asynchronous reset to idle -------------------------------
    dut.clk.value = 0
    dut.rst.value = 0
    dut.flush.value = 0
    dut.start.value = 0
    dut.funct3.value = FUNCT3_REM
    dut.a.value = a_val
    dut.b.value = b_val
    await Timer(1, unit="ns")

    dut.rst.value = 1
    await Timer(1, unit="ns")
    busy = read_bit(dut.busy, "busy", "during asynchronous reset")
    done = read_bit(dut.done, "done", "during asynchronous reset")
    assert (busy, done) == (0, 0), (
        f"async reset must leave divider idle: expected busy=0 done=0, "
        f"observed busy={busy} done={done}"
    )

    # Single clock for the DUT (10 ns period).
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    # Release reset away from any clock edge.
    await Timer(3, unit="ns")
    dut.rst.value = 0
    await Timer(2, unit="ns")
    busy = read_bit(dut.busy, "busy", "after reset release")
    done = read_bit(dut.done, "done", "after reset release")
    assert (busy, done) == (0, 0), (
        f"after reset release: expected busy=0 done=0, observed busy={busy} done={done}"
    )

    # One idle edge with start low.
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    busy = read_bit(dut.busy, "busy", "after idle edge")
    done = read_bit(dut.done, "done", "after idle edge")
    assert (busy, done) == (0, 0), (
        f"idle edge with start=0: expected busy=0 done=0, observed busy={busy} done={done}"
    )

    # ---- Focal: single start pulse with the REM selector -------------------
    dut.funct3.value = FUNCT3_REM
    dut.a.value = a_val
    dut.b.value = b_val
    dut.flush.value = 0
    dut.start.value = 1

    await RisingEdge(dut.clk)  # acceptance edge E0
    await Timer(1, unit="ns")
    dut.start.value = 0  # single-edge pulse; operands and selector stay stable

    busy = read_bit(dut.busy, "busy", "after acceptance edge")
    done = read_bit(dut.done, "done", "after acceptance edge")
    assert (busy, done) == (1, 0), (
        f"after acceptance edge: expected busy=1 done=0, observed busy={busy} done={done}"
    )

    # Bounded wait for done; busy must stay high on every cycle before it.
    latency = None
    for n in range(1, DONE_TIMEOUT_CYCLES + 1):
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")
        done = read_bit(dut.done, "done", f"{n} edge(s) after acceptance")
        busy = read_bit(dut.busy, "busy", f"{n} edge(s) after acceptance")
        if done == 1:
            latency = n
            break
        assert busy == 1, (
            f"busy must stay high until done: expected busy=1, observed busy={busy} "
            f"at {n} edge(s) after acceptance"
        )

    assert latency is not None, (
        f"done not observed: expected done=1 within {DONE_TIMEOUT_CYCLES} cycles, "
        f"observed none"
    )
    assert 1 <= latency <= MAX_LATENCY, (
        f"latency out of range: expected 1..{MAX_LATENCY}, observed {latency}"
    )

    # Done cycle: busy low, result resolved and equal to the signed remainder.
    assert busy == 0, f"in done cycle: expected busy=0, observed busy={busy}"
    result_value = dut.result.value
    assert result_value.is_resolvable, (
        f"result must be fully resolved in the done cycle: expected 0x{exp_rem:08X}, "
        f"observed {result_value}"
    )
    result = int(result_value) & MASK32
    assert result == exp_rem, (
        f"REM result: expected 0x{exp_rem:08X} (signed remainder), "
        f"observed 0x{result:08X}"
    )
    assert to_signed32(result) < 0, (
        f"REM remainder must follow the dividend sign: expected negative, "
        f"observed {to_signed32(result)}"
    )
    assert abs(to_signed32(result)) < to_signed32(b_val), (
        f"remainder magnitude: expected below {to_signed32(b_val)}, "
        f"observed {abs(to_signed32(result))}"
    )
    assert result != exp_div, (
        f"result must not be the signed quotient 0x{exp_div:08X}, observed 0x{result:08X}"
    )
    assert result != exp_remu, (
        f"result must not be the unsigned remainder 0x{exp_remu:08X}, "
        f"observed 0x{result:08X}"
    )
    assert result != exp_divu, (
        f"result must not be the unsigned quotient 0x{exp_divu:08X}, "
        f"observed 0x{result:08X}"
    )

    # Cycle after done: both done and busy low.
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    busy = read_bit(dut.busy, "busy", "on the cycle after done")
    done = read_bit(dut.done, "done", "on the cycle after done")
    assert (busy, done) == (0, 0), (
        f"cycle after done: expected busy=0 done=0, observed busy={busy} done={done}"
    )

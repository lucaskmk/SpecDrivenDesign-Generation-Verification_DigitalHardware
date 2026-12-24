import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer


FUNCT3_REMU = 0x7
TIMEOUT_CYCLES = 40
MAX_LATENCY = 36
MASK32 = 0xFFFFFFFF


def ref_remu(a, b):
    """Reference model: unsigned remainder (divisor zero returns the dividend)."""
    a &= MASK32
    b &= MASK32
    if b == 0:
        return a
    return (a % b) & MASK32


def ref_divu(a, b):
    """Reference model: unsigned quotient (divisor zero returns all ones)."""
    a &= MASK32
    b &= MASK32
    if b == 0:
        return MASK32
    return (a // b) & MASK32


def read_bit(signal, name, context):
    """Read a std_logic output, requiring it to be a resolved 0 or 1."""
    text = str(signal.value)
    assert text in ("0", "1"), (
        f"{name} must be resolved {context}: expected 0 or 1, observed {text}"
    )
    return int(text)


def read_word(signal, name, context):
    """Read a 32-bit output, requiring every bit to be resolved."""
    text = str(signal.value)
    assert len(text) > 0 and all(ch in "01" for ch in text), (
        f"{name} must be fully resolved {context}: observed {text}"
    )
    return int(signal.value)


@cocotb.test()
async def test_divider_remu_selects_unsigned_remainder(dut):
    """REMU selector sampled at acceptance delivers the unsigned remainder, not the quotient."""
    op_a = 0x00000064  # 100
    op_b = 0x00000007  # 7
    expected_rem = ref_remu(op_a, op_b)
    expected_quo = ref_divu(op_a, op_b)
    # Sanity of the chosen operands: remainder and quotient must be distinguishable.
    assert expected_rem == 0x00000002 and expected_quo == 0x0000000E, (
        f"reference model mismatch: expected rem=0x00000002 quo=0x0000000E, "
        f"observed rem=0x{expected_rem:08X} quo=0x{expected_quo:08X}"
    )
    assert expected_rem != expected_quo

    # Drive every input to a known value before anything else.
    dut.rst.value = 0
    dut.flush.value = 0
    dut.start.value = 0
    dut.funct3.value = FUNCT3_REMU
    dut.a.value = op_a
    dut.b.value = op_b

    # Single clock for the DUT.
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    # Support: asynchronous reset, checked without relying on a clock edge.
    dut.rst.value = 1
    await Timer(1, unit="ns")
    busy = read_bit(dut.busy, "busy", "during reset")
    done = read_bit(dut.done, "done", "during reset")
    assert (busy, done) == (0, 0), (
        f"async reset must leave divider idle: expected busy=0 done=0, "
        f"observed busy={busy} done={done}"
    )

    # Release reset away from a clock edge.
    await RisingEdge(dut.clk)
    await Timer(3, unit="ns")
    dut.rst.value = 0

    # One idle edge with start low: the unit must stay idle.
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    busy = read_bit(dut.busy, "busy", "while idle after reset")
    done = read_bit(dut.done, "done", "while idle after reset")
    assert (busy, done) == (0, 0), (
        f"divider must be idle after reset release: expected busy=0 done=0, "
        f"observed busy={busy} done={done}"
    )

    # Focal: a single-edge start pulse with the REMU selector.
    dut.funct3.value = FUNCT3_REMU
    dut.a.value = op_a
    dut.b.value = op_b
    dut.start.value = 1
    await RisingEdge(dut.clk)  # acceptance edge E0
    await Timer(1, unit="ns")
    dut.start.value = 0  # operands and selector remain stable

    busy = read_bit(dut.busy, "busy", "after the acceptance edge")
    done = read_bit(dut.done, "done", "after the acceptance edge")
    assert (busy, done) == (1, 0), (
        f"after acceptance: expected busy=1 done=0, observed busy={busy} done={done}"
    )

    # Bounded wait for done; busy must stay high on every cycle until then.
    latency = None
    for n in range(1, TIMEOUT_CYCLES + 1):
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")
        done = read_bit(dut.done, "done", f"at edge {n} after acceptance")
        busy = read_bit(dut.busy, "busy", f"at edge {n} after acceptance")
        if done == 1:
            latency = n
            break
        assert busy == 1, (
            f"busy must stay high until done: expected busy=1 at edge {n}, "
            f"observed busy={busy}"
        )

    assert latency is not None, (
        f"done not asserted within timeout: expected done=1 within "
        f"{TIMEOUT_CYCLES} edges, observed none"
    )
    assert 1 <= latency <= MAX_LATENCY, (
        f"latency out of range: expected 1..{MAX_LATENCY} edges, observed {latency}"
    )

    # Done cycle: busy low and result valid.
    assert busy == 0, (
        f"busy and done must never be high together: expected busy=0 in the "
        f"done cycle, observed busy={busy}"
    )
    result = read_word(dut.result, "result", "in the done cycle")
    assert result != expected_quo, (
        f"REMU must not deliver the unsigned quotient: quotient is "
        f"0x{expected_quo:08X}, expected remainder 0x{expected_rem:08X}, "
        f"observed 0x{result:08X}"
    )
    assert result == expected_rem, (
        f"REMU result mismatch for a=0x{op_a:08X} b=0x{op_b:08X}: "
        f"expected 0x{expected_rem:08X}, observed 0x{result:08X}"
    )

    # Cycle after done: done pulse lasted exactly one cycle and the unit is idle.
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    busy = read_bit(dut.busy, "busy", "on the cycle after done")
    done = read_bit(dut.done, "done", "on the cycle after done")
    assert (busy, done) == (0, 0), (
        f"cycle after done: expected busy=0 done=0, observed busy={busy} done={done}"
    )

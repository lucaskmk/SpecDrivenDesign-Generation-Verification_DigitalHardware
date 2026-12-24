import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, RisingEdge, Timer

FUNCT3_DIVU = 0x5
DIVIDEND = 0x00000064  # 100
DIVISOR = 0x00000007   # 7 (quotient 14, remainder 2)
MIN_LATENCY = 1
MAX_LATENCY = 36
TIMEOUT_CYCLES = 40
IDLE_TAIL_CYCLES = 5


def model_divu(a, b):
    """Reference model: unsigned floor quotient for an ordinary (non-zero) divisor."""
    a &= 0xFFFFFFFF
    b &= 0xFFFFFFFF
    assert b != 0, "this reference model is only used with a non-zero divisor"
    return (a // b) & 0xFFFFFFFF


def read_handshake(dut):
    """Return (busy, done) as integers from the public outputs."""
    return int(dut.busy.value), int(dut.done.value)


@cocotb.test()
async def test_divider_divu_basic_handshake(dut):
    """One accepted ordinary DIVU runs through busy/done and delivers the unsigned quotient."""
    expected = model_divu(DIVIDEND, DIVISOR)

    # ---- Support: known inputs, asynchronous reset, single clock ----
    dut.rst.value = 1
    dut.flush.value = 0
    dut.start.value = 0
    dut.funct3.value = FUNCT3_DIVU
    dut.a.value = DIVIDEND
    dut.b.value = DIVISOR
    await Timer(1, unit="ns")

    busy, done = read_handshake(dut)
    assert (busy, done) == (0, 0), (
        f"reset must leave the unit idle: expected busy=0 done=0, "
        f"observed busy={busy} done={done}"
    )

    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    # Keep reset asserted over one rising edge, then release it away from any edge.
    await RisingEdge(dut.clk)
    await FallingEdge(dut.clk)
    dut.rst.value = 0

    # One idle edge with start low: the unit must remain idle.
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    busy, done = read_handshake(dut)
    assert (busy, done) == (0, 0), (
        f"unit must be idle after reset release with start=0: expected busy=0 done=0, "
        f"observed busy={busy} done={done}"
    )

    # ---- Focal: single start pulse with DIVU and ordinary operands ----
    await FallingEdge(dut.clk)
    dut.flush.value = 0
    dut.funct3.value = FUNCT3_DIVU
    dut.a.value = DIVIDEND
    dut.b.value = DIVISOR
    dut.start.value = 1

    # Acceptance edge E0.
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    busy, done = read_handshake(dut)
    assert (busy, done) == (1, 0), (
        f"after the acceptance edge: expected busy=1 done=0, "
        f"observed busy={busy} done={done}"
    )

    # Single-edge start pulse; operands and selector stay stable.
    dut.start.value = 0

    # Wait for done with a bounded timeout; never assume a fixed latency.
    latency = 0
    done_seen = False
    for _ in range(TIMEOUT_CYCLES):
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")
        latency += 1
        busy, done = read_handshake(dut)
        if done == 1:
            done_seen = True
            break
        assert busy == 1, (
            f"busy must stay high until done: expected busy=1 at edge E{latency}, "
            f"observed busy={busy} done={done}"
        )

    assert done_seen, (
        f"expected a done pulse within {TIMEOUT_CYCLES} edges after acceptance, "
        f"observed none after {latency} edges"
    )
    assert MIN_LATENCY <= latency <= MAX_LATENCY, (
        f"latency out of contract bound: expected {MIN_LATENCY}..{MAX_LATENCY} edges, "
        f"observed {latency}"
    )

    # Done cycle: busy low and result valid.
    assert busy == 0, (
        f"busy and done must never be high together: expected busy=0 in the done cycle, "
        f"observed busy={busy}"
    )
    result_value = dut.result.value
    assert result_value.is_resolvable, (
        f"result must be fully defined in the done cycle: "
        f"expected 0x{expected:08X}, observed {result_value}"
    )
    observed = int(result_value)
    assert observed == expected, (
        f"DIVU 0x{DIVIDEND:08X} / 0x{DIVISOR:08X}: expected result 0x{expected:08X}, "
        f"observed 0x{observed:08X}"
    )

    # Cycle after done: the pulse lasts exactly one cycle and the unit is idle.
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    busy, done = read_handshake(dut)
    assert done == 0, (
        f"done must last exactly one cycle: expected done=0 on the cycle after done, "
        f"observed done={done}"
    )
    assert busy == 0, (
        f"unit must return to idle after done: expected busy=0, observed busy={busy}"
    )

    # With start low, no further activity appears.
    for cycle in range(IDLE_TAIL_CYCLES):
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")
        busy, done = read_handshake(dut)
        assert (busy, done) == (0, 0), (
            f"no activity expected with start=0 (idle cycle {cycle + 2} after done): "
            f"expected busy=0 done=0, observed busy={busy} done={done}"
        )

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, RisingEdge, Timer

OP_REMU = 0x7
MAX_DIVIDE_LATENCY = 35

# Both operands have bit 31 clear, the divisor is smaller than the dividend,
# and the division is inexact.
DIVIDEND = 0x000F4243  # 1000003
DIVISOR = 0x00000061  # 97


def remu_reference(a, b):
    """Independent integer model of REMU for a nonzero divisor."""
    ua = a & 0xFFFFFFFF
    ub = b & 0xFFFFFFFF
    return ua - (ua // ub) * ub


@cocotb.test()
async def test_remu_presents_unsigned_remainder_in_done_cycle(dut):
    """An accepted REMU shows the unsigned remainder on result while done is high."""
    expected = remu_reference(DIVIDEND, DIVISOR)

    # The remainder must be distinguishable from every other plausible output.
    others = {
        "quotient": DIVIDEND // DIVISOR,
        "dividend": DIVIDEND,
        "divisor": DIVISOR,
        "low product": (DIVIDEND * DIVISOR) & 0xFFFFFFFF,
    }
    for name, value in others.items():
        assert expected != value, (
            f"bad stimulus: remainder 0x{expected:08X} equals the {name}"
        )

    # Reset to a known idle state.
    dut.clk.value = 0
    dut.rst.value = 1
    dut.start.value = 0
    dut.op.value = OP_REMU
    dut.a.value = DIVIDEND
    dut.b.value = DIVISOR
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    await RisingEdge(dut.clk)
    await FallingEdge(dut.clk)
    dut.rst.value = 0

    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    observed = (int(dut.busy.value), int(dut.done.value))
    assert observed == (0, 0), (
        f"idle before request: expected (busy, done) = (0, 0), observed {observed}"
    )

    # Single request: start is high across exactly one accepting edge (E0).
    await FallingEdge(dut.clk)
    dut.start.value = 1
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    dut.start.value = 0

    # op, a and b stay stable. Sample every cycle until the done cycle.
    done_cycle = None
    for cycle in range(1, MAX_DIVIDE_LATENCY + 1):
        busy = int(dut.busy.value)
        done = int(dut.done.value)
        if done == 1:
            done_cycle = cycle
            break
        assert (busy, done) == (1, 0), (
            f"cycle {cycle}: expected (busy, done) = (1, 0), "
            f"observed {(busy, done)}"
        )
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")

    assert done_cycle is not None, (
        f"expected done within {MAX_DIVIDE_LATENCY} cycles, observed none"
    )

    busy = int(dut.busy.value)
    assert busy == 0, f"done cycle {done_cycle}: expected busy = 0, observed {busy}"
    result = int(dut.result.value)
    assert result == expected, (
        f"REMU(0x{DIVIDEND:08X}, 0x{DIVISOR:08X}) in cycle {done_cycle}: "
        f"expected 0x{expected:08X}, observed 0x{result:08X}"
    )

    # The done pulse lasts one cycle and the unit returns to idle.
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    observed = (int(dut.busy.value), int(dut.done.value))
    assert observed == (0, 0), (
        f"cycle after done: expected (busy, done) = (0, 0), observed {observed}"
    )

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, RisingEdge, Timer


@cocotb.test()
async def test_divu_inexact_quotient_in_done_pulse(dut):
    """One DIVU returns the truncated unsigned quotient in its done cycle."""
    op_divu = 0x5
    dividend = 0x7FEDCBA9
    divisor = 0x00001235
    max_latency = 35

    expected = dividend // divisor
    remainder = dividend % divisor
    low_product = (dividend * divisor) & 0xFFFFFFFF

    # Guard the stimulus properties that make the result discriminating.
    assert dividend < 0x80000000 and 0 < divisor < dividend, "bad operand choice"
    assert remainder != 0, "division must be inexact"
    assert expected not in (remainder, dividend, divisor, low_product), (
        "quotient must be distinguishable from other candidate values"
    )

    def flags():
        return int(dut.busy.value), int(dut.done.value)

    # Reset with every input driven to a known value.
    dut.rst.value = 1
    dut.start.value = 0
    dut.op.value = 0x0
    dut.a.value = 0x00000000
    dut.b.value = 0x00000000
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    for _ in range(2):
        await FallingEdge(dut.clk)
    dut.rst.value = 0

    await FallingEdge(dut.clk)
    assert flags() == (0, 0), (
        f"idle before request: expected (busy, done) = (0, 0), observed {flags()}"
    )

    # Present the request between edges; the next rising edge accepts it.
    dut.op.value = op_divu
    dut.a.value = dividend
    dut.b.value = divisor
    dut.start.value = 1
    await RisingEdge(dut.clk)

    # Middle of cycle 1: withdraw start, leaving op and operands unchanged.
    await FallingEdge(dut.clk)
    dut.start.value = 0
    await Timer(1, unit="ns")

    done_cycle = None
    for cycle in range(1, max_latency + 1):
        busy, done = flags()
        if done == 1:
            assert busy == 0, (
                f"done cycle {cycle}: expected busy = 0, observed {busy}"
            )
            observed = int(dut.result.value)
            assert observed == expected, (
                f"DIVU 0x{dividend:08X} / 0x{divisor:08X}: expected "
                f"0x{expected:08X}, observed 0x{observed:08X} in cycle {cycle}"
            )
            done_cycle = cycle
            break
        assert (busy, done) == (1, 0), (
            f"cycle {cycle}: expected (busy, done) = (1, 0), "
            f"observed {(busy, done)}"
        )
        await FallingEdge(dut.clk)
        await Timer(1, unit="ns")

    assert done_cycle is not None, (
        f"expected done by cycle {max_latency}, observed no done pulse"
    )

    # The cycle after the done pulse must be idle.
    await FallingEdge(dut.clk)
    await Timer(1, unit="ns")
    assert flags() == (0, 0), (
        f"cycle {done_cycle + 1}: expected (busy, done) = (0, 0), "
        f"observed {flags()}"
    )

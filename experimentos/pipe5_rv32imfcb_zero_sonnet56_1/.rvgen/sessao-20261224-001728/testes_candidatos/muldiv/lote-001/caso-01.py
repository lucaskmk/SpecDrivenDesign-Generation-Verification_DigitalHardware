import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, Timer


@cocotb.test()
async def test_single_mul_completes_through_handshake(dut):
    """One accepted MUL delivers the low product word in its done cycle, then idles."""
    op_mul = 0x0
    operand_a = 0x00000007
    operand_b = 0x0000000D
    expected = (operand_a * operand_b) & 0xFFFFFFFF
    max_multiply_latency = 2

    def handshake():
        return int(dut.busy.value), int(dut.done.value)

    # Known initial state with asynchronous reset asserted.
    dut.rst.value = 1
    dut.start.value = 0
    dut.op.value = op_mul
    dut.a.value = 0x00000000
    dut.b.value = 0x00000000
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    # Hold reset over a couple of cycles and release it away from the rising edge.
    await FallingEdge(dut.clk)
    await FallingEdge(dut.clk)
    dut.rst.value = 0

    # Leave the unit idle for one full cycle.
    await FallingEdge(dut.clk)
    await Timer(1, unit="ns")
    observed = handshake()
    assert observed == (0, 0), (
        f"idle before request: expected (busy, done) = (0, 0), observed {observed}"
    )

    # Present the request while the clock is low.
    dut.op.value = op_mul
    dut.a.value = operand_a
    dut.b.value = operand_b
    dut.start.value = 1
    await Timer(1, unit="ns")
    observed = handshake()
    assert observed == (0, 0), (
        "start asserted before accepting edge: expected (busy, done) = (0, 0), "
        f"observed {observed}"
    )

    # The next rising edge is the accepting edge E0. Each following falling edge
    # lies inside cycle k, between E(k-1) and Ek.
    done_cycle = None
    for cycle in range(1, max_multiply_latency + 1):
        await FallingEdge(dut.clk)
        # start has been high across E0 only.
        dut.start.value = 0
        await Timer(1, unit="ns")

        busy, done = handshake()
        if done == 1:
            assert busy == 0, f"done cycle {cycle}: expected busy = 0, observed {busy}"
            result = int(dut.result.value)
            assert result == expected, (
                f"done cycle {cycle}: expected result = 0x{expected:08X}, "
                f"observed 0x{result:08X}"
            )
            done_cycle = cycle
            break

        assert (busy, done) == (1, 0), (
            f"computing cycle {cycle}: expected (busy, done) = (1, 0), "
            f"observed {(busy, done)}"
        )

    assert done_cycle is not None, (
        f"expected done within {max_multiply_latency} cycles of acceptance, "
        "observed no done pulse"
    )

    # The done pulse lasts one cycle and the unit is idle afterwards.
    await FallingEdge(dut.clk)
    await Timer(1, unit="ns")
    observed = handshake()
    assert observed == (0, 0), (
        f"cycle after done cycle {done_cycle}: expected (busy, done) = (0, 0), "
        f"observed {observed}"
    )

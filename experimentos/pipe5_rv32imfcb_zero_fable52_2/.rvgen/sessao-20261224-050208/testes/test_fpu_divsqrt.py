import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer


@cocotb.test()
async def test_fpu_divsqrt_reset_idle(dut):
    """Smoke test: asynchronous reset forces busy = 0 and done = 0."""
    # Drive every input to a known value before any read.
    dut.rst.value = 1
    dut.flush.value = 0
    dut.start.value = 1  # start must be ignored while rst = 1
    dut.is_sqrt.value = 0
    dut.rm.value = 0x0
    dut.a.value = 0x3F800000
    dut.b.value = 0x40000000

    # Single free-running clock for the DUT.
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    # Asynchronous reset takes effect without a clock edge; one edge is
    # also crossed with rst still high to confirm the unit stays idle.
    await Timer(1, unit="ns")
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    busy = int(dut.busy.value)
    done = int(dut.done.value)

    assert (busy, done) == (0, 0), (
        f"With rst=1 expected busy=0 and done=0, observed busy={busy} done={done}"
    )

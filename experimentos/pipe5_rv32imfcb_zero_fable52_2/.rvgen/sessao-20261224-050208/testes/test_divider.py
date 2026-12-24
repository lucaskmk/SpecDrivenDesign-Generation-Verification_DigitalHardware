import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_divider_async_reset_idle(dut):
    """Smoke test: asynchronous reset forces busy='0' and done='0' with no clock edge."""
    # Drive every input to a known value; clk is held low so no rising edge occurs.
    dut.clk.value = 0
    dut.rst.value = 0
    dut.flush.value = 0
    dut.start.value = 0
    dut.funct3.value = 0x4
    dut.a.value = 0x00000000
    dut.b.value = 0x00000001
    await Timer(1, unit="ns")

    # Assert the asynchronous reset and wait simulation time only (no clock edge).
    dut.rst.value = 1
    await Timer(1, unit="ns")

    busy = int(dut.busy.value)
    done = int(dut.done.value)
    assert (busy, done) == (0, 0), (
        f"async reset must leave divider idle: expected busy=0 done=0, "
        f"observed busy={busy} done={done}"
    )

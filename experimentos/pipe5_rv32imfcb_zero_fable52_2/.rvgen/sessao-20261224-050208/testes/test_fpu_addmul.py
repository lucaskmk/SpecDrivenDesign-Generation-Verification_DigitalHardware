import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_reset_forces_idle(dut):
    """Smoke test: while rst = 1, busy and done are 0 without any clock edge."""
    # Drive every input to a known value; clk is held low (no rising edge).
    dut.clk.value = 0
    dut.flush.value = 0
    dut.start.value = 0
    dut.opcode.value = 0x53
    dut.funct7.value = 0x00
    dut.rm.value = 0x0
    dut.a.value = 0x3F800000
    dut.b.value = 0x40000000
    dut.c.value = 0x00000000
    dut.rst.value = 1

    # Asynchronous reset: wait simulation time only, no clock edge.
    await Timer(1, unit="ns")

    observed = (int(dut.busy.value), int(dut.done.value))
    assert observed == (0, 0), (
        f"With rst=1 expected (busy, done) = (0, 0), observed {observed}"
    )

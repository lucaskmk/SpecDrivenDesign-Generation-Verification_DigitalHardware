import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_async_reset_forces_idle(dut):
    """Asserting rst drives busy and done low without any clock edge."""
    # Drive every input to a known value; clk stays low for the whole test,
    # so the observed response can only come from the asynchronous reset.
    dut.clk.value = 0
    dut.rst.value = 0
    dut.start.value = 0
    dut.kill.value = 0
    dut.funct3.value = 0x4
    dut.op_a.value = 0x00000000
    dut.op_b.value = 0x00000001
    await Timer(1, unit="ns")

    dut.rst.value = 1
    await Timer(1, unit="ns")

    observed = (int(dut.busy.value), int(dut.done.value))
    assert observed == (0, 0), (
        f"asynchronous reset: expected (busy, done) = (0, 0), observed {observed}"
    )

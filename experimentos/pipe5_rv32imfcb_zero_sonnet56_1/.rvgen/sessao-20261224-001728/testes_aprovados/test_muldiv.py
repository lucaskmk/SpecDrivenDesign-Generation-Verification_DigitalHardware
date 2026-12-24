import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_reset_forces_idle_outputs(dut):
    """Asynchronous reset drives busy and done low without any clock edge."""
    dut.clk.value = 0
    dut.start.value = 0
    dut.op.value = 0x0
    dut.a.value = 0x00000000
    dut.b.value = 0x00000000
    dut.rst.value = 1
    await Timer(1, unit="ns")

    observed = (int(dut.busy.value), int(dut.done.value))
    assert observed == (0, 0), f"reset: expected (busy, done) = (0, 0), observed {observed}"

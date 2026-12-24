import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_reset_clears_handshake(dut):
    """Asynchronous reset drives busy and done low without a clock edge."""
    dut.clk.value = 0
    dut.rst.value = 1
    dut.start.value = 0
    dut.fp_op.value = 0x07
    dut.a.value = 0x3F800000
    dut.b.value = 0x3F800000

    await Timer(1, unit="ns")

    observed = (int(dut.busy.value), int(dut.done.value))
    assert observed == (0, 0), f"reset: expected (busy, done) = (0, 0), observed {observed}"

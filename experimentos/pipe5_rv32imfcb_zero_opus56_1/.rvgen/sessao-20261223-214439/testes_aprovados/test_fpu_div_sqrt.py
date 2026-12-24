import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_async_reset_clears_handshake(dut):
    """Asserting rst forces busy = 0 and done = 0 without any clock edge."""
    # clk is held low so that no rising edge can contribute to the result.
    dut.clk.value = 0
    dut.start.value = 0
    dut.kill.value = 0
    dut.fp_op.value = 0x0
    dut.rm.value = 0x0
    dut.fs1.value = 0x00000000
    dut.fs2.value = 0x00000000
    dut.rst.value = 1

    await Timer(1, unit="ns")

    observed = (int(dut.busy.value), int(dut.done.value))
    expected = (0, 0)
    assert observed == expected, (
        f"During asynchronous reset: expected (busy, done) = {expected}, "
        f"observed {observed}"
    )

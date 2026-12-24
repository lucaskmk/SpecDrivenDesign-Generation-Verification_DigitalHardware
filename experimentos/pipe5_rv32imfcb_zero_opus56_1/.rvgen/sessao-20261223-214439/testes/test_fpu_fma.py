import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_async_reset_clears_outputs(dut):
    """Asserting rst clears every output without any clock edge."""
    # Hold the clock low: the reset is asynchronous, so no edge is needed.
    dut.clk.value = 0
    dut.start.value = 0
    dut.kill.value = 0
    dut.fp_op.value = 0x0
    dut.rm.value = 0x0
    dut.fs1.value = 0x00000000
    dut.fs2.value = 0x00000000
    dut.fs3.value = 0x00000000
    dut.rst.value = 1

    await Timer(1, unit="ns")

    observed = (
        int(dut.busy.value),
        int(dut.done.value),
        int(dut.result.value),
        int(dut.flags.value),
    )
    expected = (0, 0, 0x00000000, 0x00)

    assert observed == expected, (
        "outputs during rst=1: expected "
        f"busy={expected[0]} done={expected[1]} "
        f"result=0x{expected[2]:08X} flags=0x{expected[3]:02X}, observed "
        f"busy={observed[0]} done={observed[1]} "
        f"result=0x{observed[2]:08X} flags=0x{observed[3]:02X}"
    )

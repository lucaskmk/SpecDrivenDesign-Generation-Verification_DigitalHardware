import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_reset_forces_idle(dut):
    """Asynchronous reset drives busy and done low without a clock edge."""
    dut.clk.value = 0
    dut.rst.value = 1
    dut.start.value = 0
    dut.fp_op.value = 0x00
    dut.rm.value = 0x0
    dut.a.value = 0x00000000
    dut.b.value = 0x00000000
    dut.c.value = 0x00000000

    await Timer(1, unit="ns")

    observed = (int(dut.busy.value), int(dut.done.value))
    assert observed == (0, 0), (
        f"during reset expected (busy, done) = (0, 0), observed {observed}"
    )

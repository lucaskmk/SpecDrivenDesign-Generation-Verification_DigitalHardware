import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer


@cocotb.test()
async def finite_divided_by_positive_zero_completes_with_dz(dut):
    dut.rst.value = 1
    dut.start.value = 0
    dut.sqrt_mode.value = 0
    dut.rm.value = 0x0  # RNE
    dut.operand_a.value = 0x3F800000  # +1.0
    dut.operand_b.value = 0x00000000  # +0.0

    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    await Timer(1, unit="ns")

    assert (
        int(dut.busy.value),
        int(dut.done.value),
        int(dut.result.value),
        int(dut.flags.value),
    ) == (0, 0, 0x00000000, 0x00), "Reset outputs should be idle and zero"

    dut.rst.value = 0
    dut.start.value = 1

    # This rising edge accepts the division request.
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    assert int(dut.busy.value) == 1, "Accepted division should assert busy"
    assert int(dut.done.value) == 0, "Division should not be done on acceptance"

    dut.start.value = 0

    for _ in range(40):
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")

        busy = int(dut.busy.value)
        done = int(dut.done.value)
        assert not (busy and done), "busy and done must not be asserted together"

        if done:
            assert busy == 0, "Completed division should have busy low"
            assert int(dut.result.value) == 0x7F800000, (
                "Expected +infinity (0x7F800000) for +1.0 / +0.0"
            )
            assert int(dut.flags.value) == 0x08, (
                "Expected DZ only (0x08) for +1.0 / +0.0"
            )
            return

    assert False, "Division did not complete within 40 rising edges after acceptance"

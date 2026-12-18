import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer


@cocotb.test()
async def division_request_completion_protocol(dut):
    dut.clk.value = 0
    dut.rst.value = 1
    dut.start.value = 0
    dut.sqrt_mode.value = 0
    dut.rm.value = 0x0
    dut.operand_a.value = 0x3F800000
    dut.operand_b.value = 0x40000000

    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    await Timer(1, unit="ns")

    assert (
        int(dut.busy.value),
        int(dut.done.value),
        int(dut.result.value),
        int(dut.flags.value),
    ) == (0, 0, 0x00000000, 0x00), "Reset outputs should be idle and zero"

    dut.rst.value = 0
    await Timer(1, unit="ns")

    dut.start.value = 1
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    assert int(dut.busy.value) == 1, "Accepted division request should assert busy"
    assert int(dut.done.value) == 0, "done should be low after request acceptance"
    assert not (
        int(dut.busy.value) and int(dut.done.value)
    ), "busy and done must never be asserted together"

    dut.start.value = 0

    completed = False
    for edge in range(1, 41):
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")

        busy = int(dut.busy.value)
        done = int(dut.done.value)
        assert not (busy and done), "busy and done must never be asserted together"

        if done:
            assert busy == 0, "busy must be low on the completion edge"
            completed = True
            break

        assert busy == 1, (
            f"busy should remain asserted until completion; observed idle at edge {edge}"
        )

    assert completed, "Division request did not complete within 40 rising edges"

    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    assert int(dut.done.value) == 0, "done should be a one-cycle completion pulse"
    assert int(dut.busy.value) == 0, "Unit should return to idle after completion"
    assert not (
        int(dut.busy.value) and int(dut.done.value)
    ), "busy and done must never be asserted together"

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer


@cocotb.test()
async def exact_sqrt_request_completes_with_clear_flags(dut):
    dut.clk.value = 0
    dut.rst.value = 1
    dut.start.value = 0
    dut.sqrt_mode.value = 0
    dut.rm.value = 0x0
    dut.operand_a.value = 0x00000000
    dut.operand_b.value = 0x00000000

    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    await Timer(1, unit="ns")

    assert (
        int(dut.busy.value),
        int(dut.done.value),
        int(dut.result.value),
        int(dut.flags.value),
    ) == (0, 0, 0x00000000, 0x00), "Reset outputs should be idle and zero"

    dut.rst.value = 0

    async def issue_and_wait(mode, rm, operand_a, operand_b):
        dut.sqrt_mode.value = mode
        dut.rm.value = rm
        dut.operand_a.value = operand_a
        dut.operand_b.value = operand_b
        dut.start.value = 1

        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")
        assert int(dut.busy.value) == 1, "Accepted request should assert busy"
        assert int(dut.done.value) == 0, "Accepted request should not yet be done"

        dut.start.value = 0

        for _ in range(40):
            await RisingEdge(dut.clk)
            await Timer(1, unit="ns")

            busy = int(dut.busy.value)
            done = int(dut.done.value)
            assert not (busy and done), "busy and done must not be asserted together"

            if done:
                assert busy == 0, "Completed request should no longer be busy"
                return int(dut.result.value), int(dut.flags.value)

            assert busy == 1, "Request should remain busy until completion"

        raise AssertionError("Request did not complete within 40 rising edges")

    div_result, div_flags = await issue_and_wait(
        0, 0x0, 0x3F800000, 0x40000000
    )
    assert (div_result, div_flags) == (
        0x3F000000,
        0x00,
    ), "Exact 1.0 / 2.0 should produce 0.5 with clear flags"

    sqrt_result, sqrt_flags = await issue_and_wait(
        1, 0x0, 0x40800000, 0x40400000
    )
    assert (sqrt_result, sqrt_flags) == (
        0x40000000,
        0x00,
    ), "Exact sqrt(4.0) should produce 2.0 with clear flags"

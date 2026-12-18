import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer


@cocotb.test()
async def positive_dividend_negative_divisor_quotient(dut):
    dut.rst.value = 1
    dut.start.value = 0
    dut.signed_mode.value = 1
    dut.remainder_mode.value = 0
    dut.dividend.value = 0x00000017
    dut.divisor.value = 0xFFFFFFFC

    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    await Timer(1, unit="ns")

    dut.rst.value = 0
    dut.start.value = 1

    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    accepted = (
        int(dut.busy.value),
        int(dut.done.value),
        int(dut.result.value),
    )

    dut.start.value = 0
    intermediate = []
    for _ in range(31):
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")
        intermediate.append((int(dut.busy.value), int(dut.done.value)))

    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    completed = (
        int(dut.busy.value),
        int(dut.done.value),
        int(dut.result.value),
    )

    assert (
        accepted == (1, 0, 0)
        and all(state == (1, 0) for state in intermediate)
        and completed == (0, 1, 0xFFFFFFFB)
    ), (
        "Expected signed 23 / -4 to remain busy for 31 periods, then "
        "complete with the truncated negative quotient 0xFFFFFFFB; "
        f"observed acceptance={accepted}, intermediate={intermediate}, "
        f"completion={completed}"
    )

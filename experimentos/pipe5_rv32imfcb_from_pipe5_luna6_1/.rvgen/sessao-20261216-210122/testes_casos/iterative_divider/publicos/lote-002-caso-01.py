import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer


@cocotb.test()
async def unsigned_remainder_completes_after_32_periods(dut):
    dut.rst.value = 1
    dut.start.value = 0
    dut.signed_mode.value = 0
    dut.remainder_mode.value = 1
    dut.dividend.value = 0xFFFFFFF9
    dut.divisor.value = 0x00000002

    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    await Timer(1, unit="ns")

    reset_state = (
        int(dut.busy.value),
        int(dut.done.value),
        int(dut.result.value),
    )
    assert reset_state == (0, 0, 0x00000000), (
        "Expected reset state (busy=0, done=0, result=0x00000000); "
        f"observed {reset_state}"
    )

    dut.rst.value = 0
    dut.start.value = 1
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    accepted = (
        int(dut.busy.value),
        int(dut.done.value),
        int(dut.result.value),
    )
    assert accepted == (1, 0, 0x00000000), (
        "Expected unsigned remainder request acceptance with "
        "busy=1, done=0, result=0x00000000; "
        f"observed {accepted}"
    )

    dut.start.value = 0

    for period in range(1, 32):
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")
        state = (int(dut.busy.value), int(dut.done.value))
        assert state == (1, 0), (
            f"Expected busy=1 and done=0 after period {period} of 32; "
            f"observed {state}"
        )

    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    completed = (
        int(dut.busy.value),
        int(dut.done.value),
        int(dut.result.value),
    )
    assert completed == (0, 1, 0x00000001), (
        "Expected unsigned remainder of 0xFFFFFFF9 by 0x00000002 to "
        "complete after 32 periods with busy=0, done=1, "
        "result=0x00000001; "
        f"observed {completed}"
    )

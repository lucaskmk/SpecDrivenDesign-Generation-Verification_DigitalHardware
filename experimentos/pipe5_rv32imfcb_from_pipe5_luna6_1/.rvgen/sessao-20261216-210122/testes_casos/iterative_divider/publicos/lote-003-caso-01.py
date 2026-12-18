import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer


@cocotb.test()
async def signed_remainder_keeps_dividend_sign(dut):
    dut.rst.value = 1
    dut.start.value = 0
    dut.signed_mode.value = 1
    dut.remainder_mode.value = 1
    dut.dividend.value = 0xFFFFFFF9  # -7
    dut.divisor.value = 0x00000003  # 3

    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    await Timer(1, unit="ns")

    reset_state = (
        int(dut.busy.value),
        int(dut.done.value),
        int(dut.result.value),
    )
    assert reset_state == (0, 0, 0x00000000), (
        "Expected reset outputs busy=0, done=0, result=0x00000000; "
        f"observed {reset_state}"
    )

    dut.rst.value = 0
    dut.start.value = 1
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    accepted_state = (
        int(dut.busy.value),
        int(dut.done.value),
        int(dut.result.value),
    )
    assert accepted_state == (1, 0, 0x00000000), (
        "Expected signed remainder request acceptance with busy=1, done=0, "
        f"and unchanged result; observed {accepted_state}"
    )

    dut.start.value = 0
    intermediate_states = []
    for _ in range(31):
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")
        intermediate_states.append(
            (
                int(dut.busy.value),
                int(dut.done.value),
                int(dut.result.value),
            )
        )

    expected_intermediate = (1, 0, 0x00000000)
    assert all(state == expected_intermediate for state in intermediate_states), (
        "Expected the divider to remain busy with done=0 and result "
        f"0x00000000 for the first 31 periods; observed {intermediate_states}"
    )

    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    completion_state = (
        int(dut.busy.value),
        int(dut.done.value),
        int(dut.result.value),
    )
    assert completion_state == (0, 1, 0xFFFFFFFF), (
        "Expected -7 rem 3 to complete with busy=0, done=1, "
        f"result=0xFFFFFFFF; observed {completion_state}"
    )

    result = completion_state[2]
    assert result != 0 and (result & 0x80000000) != 0, (
        "Expected the nonzero signed remainder to have the negative "
        f"dividend's sign; observed result=0x{result:08X}"
    )

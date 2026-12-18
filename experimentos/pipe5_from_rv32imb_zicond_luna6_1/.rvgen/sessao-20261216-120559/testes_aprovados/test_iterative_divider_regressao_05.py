import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer


@cocotb.test()
async def test_signed_division_and_remainder_regression(dut):
    # Initialize every input before observing the DUT.
    dut.clk.value = 0
    dut.rst.value = 1
    dut.start.value = 0
    dut.signed_mode.value = 0
    dut.remainder_mode.value = 0
    dut.dividend.value = 0x00000000
    dut.divisor.value = 0x00000000

    clock_task = cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    await Timer(1, unit="ns")

    assert int(dut.busy.value) == 0, (
        f"Reset busy expected 0, observed {int(dut.busy.value)}"
    )
    assert int(dut.done.value) == 0, (
        f"Reset done expected 0, observed {int(dut.done.value)}"
    )
    assert int(dut.result.value) == 0x00000000, (
        f"Reset result expected 0x00000000, observed 0x{int(dut.result.value):08X}"
    )

    dut.rst.value = 0
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    async def run_request(
        dividend,
        divisor,
        signed_mode,
        remainder_mode,
        expected,
        label,
    ):
        previous_result = int(dut.result.value)

        dut.dividend.value = dividend
        dut.divisor.value = divisor
        dut.signed_mode.value = signed_mode
        dut.remainder_mode.value = remainder_mode
        dut.start.value = 1

        # The request is accepted on this rising edge.
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")
        dut.start.value = 0

        assert int(dut.busy.value) == 1, (
            f"{label}: acceptance expected busy 1, observed {int(dut.busy.value)}"
        )
        assert int(dut.done.value) == 0, (
            f"{label}: acceptance expected done 0, observed {int(dut.done.value)}"
        )
        assert int(dut.result.value) == previous_result, (
            f"{label}: result during acceptance expected 0x{previous_result:08X}, "
            f"observed 0x{int(dut.result.value):08X}"
        )

        # Completion must occur exactly 32 periods after acceptance.
        for cycle in range(1, 32):
            await RisingEdge(dut.clk)
            await Timer(1, unit="ns")
            assert int(dut.busy.value) == 1, (
                f"{label}: cycle {cycle} expected busy 1, "
                f"observed {int(dut.busy.value)}"
            )
            assert int(dut.done.value) == 0, (
                f"{label}: cycle {cycle} expected done 0, "
                f"observed {int(dut.done.value)}"
            )
            assert int(dut.result.value) == previous_result, (
                f"{label}: cycle {cycle} expected result 0x{previous_result:08X}, "
                f"observed 0x{int(dut.result.value):08X}"
            )

        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")
        assert int(dut.busy.value) == 0, (
            f"{label}: completion expected busy 0, observed {int(dut.busy.value)}"
        )
        assert int(dut.done.value) == 1, (
            f"{label}: completion expected done 1, observed {int(dut.done.value)}"
        )
        assert int(dut.result.value) == expected, (
            f"{label}: expected result 0x{expected:08X}, "
            f"observed 0x{int(dut.result.value):08X}"
        )

        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")
        assert int(dut.busy.value) == 0, (
            f"{label}: idle expected busy 0, observed {int(dut.busy.value)}"
        )
        assert int(dut.done.value) == 0, (
            f"{label}: done pulse expected 0 on next edge, "
            f"observed {int(dut.done.value)}"
        )
        assert int(dut.result.value) == expected, (
            f"{label}: idle result expected 0x{expected:08X}, "
            f"observed 0x{int(dut.result.value):08X}"
        )

    # Signed negative dividend: quotient truncates toward zero; remainder
    # keeps the dividend's sign.
    await run_request(
        0xFFFFFFF9, 0x00000002, 1, 0, 0xFFFFFFFD,
        "negative dividend signed quotient",
    )
    await run_request(
        0xFFFFFFF9, 0x00000002, 1, 1, 0xFFFFFFFF,
        "negative dividend signed remainder",
    )

    # Negative divisor cases exercise the other sign combination.
    await run_request(
        0x00000007, 0xFFFFFFFE, 1, 0, 0xFFFFFFFD,
        "positive dividend negative divisor quotient",
    )
    await run_request(
        0x00000007, 0xFFFFFFFE, 1, 1, 0x00000001,
        "positive dividend negative divisor remainder",
    )
    await run_request(
        0xFFFFFFF9, 0xFFFFFFFE, 1, 0, 0x00000003,
        "negative dividend negative divisor quotient",
    )
    await run_request(
        0xFFFFFFF9, 0xFFFFFFFE, 1, 1, 0xFFFFFFFF,
        "negative dividend negative divisor remainder",
    )

    # Signed overflow and division-by-zero special cases.
    await run_request(
        0x80000000, 0xFFFFFFFF, 1, 0, 0x80000000,
        "signed quotient overflow",
    )
    await run_request(
        0x80000000, 0xFFFFFFFF, 1, 1, 0x00000000,
        "signed remainder overflow",
    )
    await run_request(
        0x00000005, 0x00000000, 1, 0, 0xFFFFFFFF,
        "signed quotient by zero",
    )
    await run_request(
        0x00000005, 0x00000000, 1, 1, 0x00000005,
        "signed remainder by zero",
    )

    clock_task.cancel()

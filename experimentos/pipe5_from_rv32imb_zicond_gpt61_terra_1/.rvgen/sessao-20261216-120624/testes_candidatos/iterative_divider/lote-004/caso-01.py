import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, RisingEdge, Timer


@cocotb.test()
async def test_positive_inexact_signed_division(dut):
    def check_state(ready, busy, done):
        observed = (
            int(dut.ready.value),
            int(dut.busy.value),
            int(dut.done.value),
        )
        expected = (ready, busy, done)
        assert observed == expected, (
            f"Expected (ready, busy, done)={expected}, observed {observed}"
        )

    dut.clk.value = 0
    dut.rst.value = 1
    dut.start.value = 0
    dut.funct3.value = 0x0
    dut.dividend.value = 0x00000000
    dut.divisor.value = 0x00000000
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    await Timer(1, unit="ns")
    check_state(1, 0, 0)

    dut.rst.value = 0
    await Timer(1, unit="ns")
    check_state(1, 0, 0)

    await FallingEdge(dut.clk)
    dut.funct3.value = 0x4  # DIV
    dut.dividend.value = 0x00000007
    dut.divisor.value = 0x00000002
    dut.start.value = 1

    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    check_state(0, 1, 0)
    dut.start.value = 0

    for _ in range(64):
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")
        if int(dut.done.value) == 1:
            check_state(0, 0, 1)
            observed = int(dut.result.value)
            assert observed == 0x00000003, (
                f"Expected quotient 0x00000003, observed 0x{observed:08X}"
            )
            break
        check_state(0, 1, 0)
    else:
        assert False, "Expected completion within 64 rising edges, observed no completion"

    await FallingEdge(dut.clk)
    await Timer(1, unit="ns")
    check_state(0, 0, 1)
    observed = int(dut.result.value)
    assert observed == 0x00000003, (
        f"Expected stable quotient 0x00000003, observed 0x{observed:08X}"
    )

    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    check_state(1, 0, 0)

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer


@cocotb.test()
async def test_supported_request_enters_computing(dut):
    def check_state(expected, context):
        observed = (
            int(dut.ready.value),
            int(dut.busy.value),
            int(dut.done.value),
        )
        assert observed == expected, (
            f"{context}: expected (ready, busy, done)={expected}, "
            f"observed {observed}"
        )

    dut.clk.value = 0
    dut.rst.value = 1
    dut.start.value = 0
    dut.funct3.value = 0x4
    dut.dividend.value = 0x00000025
    dut.divisor.value = 0x00000005

    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    await Timer(1, unit="ns")
    check_state((1, 0, 0), "during reset")

    dut.rst.value = 0
    await Timer(1, unit="ns")
    check_state((1, 0, 0), "after reset release")

    dut.start.value = 1
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    check_state((0, 1, 0), "after request acceptance")
    dut.start.value = 0

    completed = False
    for edge in range(1, 65):
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")
        if int(dut.done.value) == 1:
            check_state((0, 0, 1), f"completion at edge {edge}")
            completed = True
            break
        check_state((0, 1, 0), f"computing at edge {edge}")

    assert completed, "Expected completion within 64 edges, observed none"

    result = int(dut.result.value)
    await Timer(2, unit="ns")
    check_state((0, 0, 1), "before result consumption")
    observed_result = int(dut.result.value)
    assert observed_result == result, (
        f"Expected stable result 0x{result:08X}, "
        f"observed 0x{observed_result:08X}"
    )

    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    check_state((1, 0, 0), "after result consumption")

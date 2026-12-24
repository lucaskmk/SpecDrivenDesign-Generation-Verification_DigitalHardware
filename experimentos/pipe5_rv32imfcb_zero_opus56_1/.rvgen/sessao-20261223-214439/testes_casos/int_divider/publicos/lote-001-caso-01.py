import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, RisingEdge, Timer


@cocotb.test()
async def test_divu_single_request_completes(dut):
    """One DIVU of 100 by 7 accepted from idle delivers 14 in its done cycle."""
    funct3_divu = 0x5
    dividend = 0x00000064
    divisor = 0x00000007
    expected_quotient = 0x0000000E
    busy_cycles = 32
    completion_cycle = 32
    last_checked_cycle = 36

    def check_status(expected, when):
        observed = (int(dut.busy.value), int(dut.done.value))
        assert observed == expected, (
            f"{when}: expected (busy, done) = {expected}, observed {observed}"
        )

    # Support: known inputs, asynchronous reset, then release away from the
    # rising edge with no request pending.
    dut.rst.value = 1
    dut.start.value = 0
    dut.kill.value = 0
    dut.funct3.value = 0x0
    dut.op_a.value = 0x00000000
    dut.op_b.value = 0x00000001
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    await RisingEdge(dut.clk)
    await FallingEdge(dut.clk)
    dut.rst.value = 0
    await FallingEdge(dut.clk)

    # Present the request between edges; it must not be visible before E0.
    dut.funct3.value = funct3_divu
    dut.op_a.value = dividend
    dut.op_b.value = divisor
    dut.start.value = 1
    await Timer(1, unit="ns")
    check_status((0, 0), "request presented, before acceptance edge E0")

    # Cycle n is the interval that follows rising edge En. The loop is bounded,
    # so a missing or late done pulse fails instead of hanging.
    for cycle in range(last_checked_cycle + 1):
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")

        if cycle == 0:
            # Single-cycle request: remove it and replace the captured inputs.
            dut.start.value = 0
            dut.funct3.value = 0x7
            dut.op_a.value = 0x00000032
            dut.op_b.value = 0x00000008
            await Timer(1, unit="ns")

        if cycle < busy_cycles:
            check_status((1, 0), f"iteration cycle {cycle}")
        elif cycle == completion_cycle:
            check_status((0, 1), f"completion cycle {cycle}")
            observed_result = int(dut.result.value)
            assert observed_result == expected_quotient, (
                f"DIVU 0x{dividend:08X} by 0x{divisor:08X}: "
                f"expected result 0x{expected_quotient:08X}, "
                f"observed 0x{observed_result:08X}"
            )
        else:
            check_status((0, 0), f"idle cycle {cycle} after completion")

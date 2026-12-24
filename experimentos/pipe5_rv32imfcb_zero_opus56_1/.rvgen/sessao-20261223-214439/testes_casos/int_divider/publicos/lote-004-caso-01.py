import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, RisingEdge, Timer


@cocotb.test()
async def test_rem_negative_dividend_remainder_takes_dividend_sign(dut):
    """REM of a negative dividend delivers a negative, truncated remainder."""
    funct3_rem = 0x6
    funct3_divu = 0x5
    max_wait_cycles = 40

    # -17 REM 5: the quotient truncates to -3, so the remainder is -2.
    # Every plausible wrong result differs from 0xFFFFFFFE:
    #   floor modulo             0x00000003
    #   uncorrected magnitude    0x00000002
    #   unsigned remainder       0x00000004
    #   signed quotient          0xFFFFFFFD
    #   unsigned quotient        0x3333332F
    dividend = 0xFFFFFFEF
    divisor = 0x00000005
    expected = 0xFFFFFFFE

    # Drive every input to a known value before starting the clock.
    dut.rst.value = 1
    dut.start.value = 0
    dut.kill.value = 0
    dut.funct3.value = 0x4
    dut.op_a.value = 0x00000000
    dut.op_b.value = 0x00000001
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    # Hold reset across a rising edge and release it away from the next one.
    await RisingEdge(dut.clk)
    await FallingEdge(dut.clk)
    dut.rst.value = 0

    # Present a single-cycle REM request from idle.
    await FallingEdge(dut.clk)
    dut.funct3.value = funct3_rem
    dut.op_a.value = dividend
    dut.op_b.value = divisor
    dut.start.value = 1

    # The request is accepted at this edge. Then remove it and replace the
    # selector and operands with DIVU 100 / 7, whose result is 0x0000000E.
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    dut.start.value = 0
    dut.funct3.value = funct3_divu
    dut.op_a.value = 0x00000064
    dut.op_b.value = 0x00000007

    # Bounded wait for the completion cycle.
    done_seen = False
    for _ in range(max_wait_cycles):
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")
        if int(dut.done.value) == 1:
            done_seen = True
            break

    assert done_seen, (
        f"REM 0x{dividend:08X} by 0x{divisor:08X}: expected done = 1 within "
        f"{max_wait_cycles} cycles after acceptance, observed done = 0 throughout"
    )

    # Still inside the completion cycle, where result is valid.
    observed = int(dut.result.value)
    assert observed == expected, (
        f"REM 0x{dividend:08X} by 0x{divisor:08X}: expected result "
        f"0x{expected:08X}, observed 0x{observed:08X}"
    )

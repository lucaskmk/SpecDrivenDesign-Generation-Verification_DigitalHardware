import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, RisingEdge, Timer


@cocotb.test()
async def test_div_negative_dividend_truncates_toward_zero(dut):
    """DIV of -7 by 2 delivers -3, the quotient truncated toward zero."""
    funct3_div = 0x4
    dividend = 0xFFFFFFF9  # -7 in two's complement
    divisor = 0x00000002
    # Magnitude quotient 7 / 2 = 3, negated: -3.
    # Wrong alternatives are all distinct from it:
    #   floor quotient 0xFFFFFFFC, unsigned quotient 0x7FFFFFFC,
    #   signed remainder 0xFFFFFFFF, unsigned remainder 0x00000001.
    expected = 0xFFFFFFFD
    max_wait_cycles = 40

    # Drive every input to a known value with reset asserted.
    dut.rst.value = 1
    dut.start.value = 0
    dut.kill.value = 0
    dut.funct3.value = 0x0
    dut.op_a.value = 0x00000000
    dut.op_b.value = 0x00000001
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    # Release reset away from the active edge; the unit is idle.
    await RisingEdge(dut.clk)
    await FallingEdge(dut.clk)
    dut.rst.value = 0

    # Present a single one-cycle DIV request.
    await FallingEdge(dut.clk)
    dut.funct3.value = funct3_div
    dut.op_a.value = dividend
    dut.op_b.value = divisor
    dut.start.value = 1

    # Acceptance edge, then remove the request and replace all its inputs.
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    dut.start.value = 0
    dut.funct3.value = 0x7
    dut.op_a.value = 0x00000064
    dut.op_b.value = 0x00000007

    # Bounded wait for completion, sampling after outputs settle.
    done_seen = False
    for _ in range(max_wait_cycles):
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")
        if int(dut.done.value) == 1:
            done_seen = True
            break

    assert done_seen, (
        f"DIV 0x{dividend:08X} by 0x{divisor:08X}: expected done = 1 within "
        f"{max_wait_cycles} cycles, observed done = 0 throughout"
    )

    # done is high in this cycle, so result is valid.
    observed = int(dut.result.value)
    assert observed == expected, (
        f"DIV 0x{dividend:08X} by 0x{divisor:08X}: expected result "
        f"0x{expected:08X}, observed 0x{observed:08X}"
    )

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, RisingEdge, Timer


@cocotb.test()
async def test_fdiv_exact_quotient(dut):
    """FDIV.S delivers the exact quotient fs1 / fs2 with no exception flags."""
    max_latency_edges = 64

    fp_op_fdiv = 0x0
    rm_rne = 0x0

    # 6.0 / 3.0 = 2.0 exactly. Swapped operands would give 0.5 (0x3F000000),
    # so the operand order is visible in the result.
    dividend = 0x40C00000
    divisor = 0x40400000
    expected_result = 0x40000000
    expected_flags = 0x00

    # Drive every input to a known value before starting the clock.
    dut.rst.value = 1
    dut.start.value = 0
    dut.kill.value = 0
    dut.fp_op.value = fp_op_fdiv
    dut.rm.value = rm_rne
    dut.fs1.value = 0x00000000
    dut.fs2.value = 0x00000000

    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    # Hold reset across a rising edge, then release it away from one.
    await RisingEdge(dut.clk)
    await FallingEdge(dut.clk)
    dut.rst.value = 0

    # Present one request while idle, well before the acceptance edge.
    dut.fs1.value = dividend
    dut.fs2.value = divisor
    dut.start.value = 1

    # Acceptance edge E0, after which the request is withdrawn.
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    dut.start.value = 0

    # Support condition: done must appear after one of the edges E1 to E64.
    completed = False
    for _ in range(max_latency_edges):
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")
        if int(dut.done.value) == 1:
            completed = True
            break

    assert completed, (
        f"FDIV.S 0x{dividend:08X} / 0x{divisor:08X}: expected done = 1 within "
        f"{max_latency_edges} edges after acceptance, observed done = 0"
    )

    # Still inside the completion cycle: result and flags are valid here.
    observed_result = int(dut.result.value)
    observed_flags = int(dut.flags.value)

    assert observed_result == expected_result, (
        f"FDIV.S 0x{dividend:08X} / 0x{divisor:08X}: expected result "
        f"0x{expected_result:08X}, observed 0x{observed_result:08X}"
    )
    assert observed_flags == expected_flags, (
        f"FDIV.S 0x{dividend:08X} / 0x{divisor:08X}: expected flags "
        f"0x{expected_flags:02X}, observed 0x{observed_flags:02X}"
    )

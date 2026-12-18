import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer


@cocotb.test()
async def test_fpu_div_sqrt_fdiv_div_by_zero(dut):
    """Verify FDIV.S with finite positive normal / +0.0 yields +Inf and DZ flag only."""
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    # Apply asynchronous reset and initialize all inputs to known values
    dut.rst.value = 1
    dut.start.value = 0
    dut.is_sqrt.value = 0
    dut.a.value = 0x3F800000  # +1.0 (finite positive normal)
    dut.b.value = 0x00000000  # +0.0 (positive zero divisor)
    dut.rm.value = 0x0        # RNE rounding mode

    await Timer(1, unit="ns")
    dut.rst.value = 0

    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    assert int(dut.busy.value) == 0, (
        f"Expected busy=0 in idle state after reset, got {int(dut.busy.value)}"
    )
    assert int(dut.done.value) == 0, (
        f"Expected done=0 in idle state after reset, got {int(dut.done.value)}"
    )

    # Initiate a single FDIV.S operation, keeping operand and mode inputs constant
    dut.start.value = 1
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    dut.start.value = 0

    assert int(dut.busy.value) == 1, (
        f"Expected busy=1 after start acceptance, got {int(dut.busy.value)}"
    )
    assert int(dut.done.value) == 0, (
        f"Expected done=0 while operation begins, got {int(dut.done.value)}"
    )

    max_cycles = 64
    cycles = 0
    while int(dut.done.value) == 0:
        assert int(dut.busy.value) == 1, (
            f"Expected busy=1 while waiting for done (cycle {cycles}), got {int(dut.busy.value)}"
        )
        assert cycles < max_cycles, (
            f"Expected FDIV.S to complete within {max_cycles} cycles, timed out with done=0"
        )
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")
        cycles += 1

    observed_done = int(dut.done.value)
    observed_busy = int(dut.busy.value)
    observed_result = int(dut.result.value)
    observed_fflags = int(dut.fflags.value)

    assert observed_done == 1, f"Expected done=1 at completion, got {observed_done}"
    assert observed_busy == 0, f"Expected busy=0 when done asserts, got {observed_busy}"
    assert observed_result == 0x7F800000, (
        f"Expected result 0x7F800000 (+Inf) for 0x3F800000 / 0x00000000, "
        f"got 0x{observed_result:08X}"
    )
    assert observed_fflags == 0x08, (
        f"Expected fflags 0x08 (DZ only) for 0x3F800000 / 0x00000000, "
        f"got 0x{observed_fflags:02X}"
    )

    # Verify done pulses for a single cycle while busy remains deasserted
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    assert int(dut.done.value) == 0, (
        f"Expected done=0 on cycle after completion pulse, got {int(dut.done.value)}"
    )
    assert int(dut.busy.value) == 0, (
        f"Expected busy=0 on cycle after completion pulse, got {int(dut.busy.value)}"
    )

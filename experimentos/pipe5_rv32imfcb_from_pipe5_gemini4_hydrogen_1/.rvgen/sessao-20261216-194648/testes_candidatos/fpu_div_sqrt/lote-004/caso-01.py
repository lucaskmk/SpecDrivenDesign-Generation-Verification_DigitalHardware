import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer


@cocotb.test()
async def test_fpu_div_sqrt_fdiv_negative_dividend_exact(dut):
    """Verify FDIV.S with negative finite normal dividend and positive finite normal divisor under RNE."""
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    # Apply asynchronous reset with all inputs driven to known idle values
    dut.rst.value = 1
    dut.start.value = 0
    dut.is_sqrt.value = 0
    dut.a.value = 0x00000000
    dut.b.value = 0x00000000
    dut.rm.value = 0x0
    await Timer(1, unit="ns")

    # Release reset and confirm clean idle state
    dut.rst.value = 0
    await Timer(1, unit="ns")
    assert int(dut.busy.value) == 0, f"Expected busy 0 after reset release, got {int(dut.busy.value)}"
    assert int(dut.done.value) == 0, f"Expected done 0 after reset release, got {int(dut.done.value)}"

    # Drive FDIV.S (-6.0 / 2.0 = -3.0) in RNE (rm = 0x0) and hold inputs constant until completion
    dividend = 0xC0C00000  # -6.0 in IEEE-754 binary32
    divisor = 0x40000000   # +2.0 in IEEE-754 binary32
    expected_result = 0xC0400000  # -3.0 in IEEE-754 binary32
    expected_fflags = 0x0

    dut.is_sqrt.value = 0
    dut.a.value = dividend
    dut.b.value = divisor
    dut.rm.value = 0x0
    dut.start.value = 1

    # Capture start on rising edge and enter busy window
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    assert int(dut.busy.value) == 1, f"Expected busy 1 after accepting start, got {int(dut.busy.value)}"
    assert int(dut.done.value) == 0, f"Expected done 0 during initial busy cycle, got {int(dut.done.value)}"

    # Wait in busy window until completion pulse
    max_cycles = 64
    for _ in range(max_cycles):
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")
        if int(dut.done.value) == 1:
            break

    done_val = int(dut.done.value)
    busy_val = int(dut.busy.value)
    result_val = int(dut.result.value)
    fflags_val = int(dut.fflags.value)

    assert done_val == 1, f"Expected done 1 at completion within {max_cycles} cycles, got {done_val}"
    assert busy_val == 0, f"Expected busy 0 at completion, got {busy_val}"
    assert result_val == expected_result, (
        f"Expected result 0x{expected_result:08X}, got 0x{result_val:08X}"
    )
    assert fflags_val == expected_fflags, (
        f"Expected fflags 0x{expected_fflags:02X}, got 0x{fflags_val:02X}"
    )

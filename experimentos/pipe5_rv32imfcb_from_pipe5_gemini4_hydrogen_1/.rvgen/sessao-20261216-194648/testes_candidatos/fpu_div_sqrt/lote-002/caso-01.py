import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer


@cocotb.test()
async def test_fpu_div_sqrt_fsqrt_positive_normal_rne(dut):
    """Verify FSQRT.S decoding (is_sqrt = 1) on a positive normal operand under RNE."""
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    operand_a = 0x40800000  # +4.0 in IEEE-754 binary32 (exact sqrt = +2.0)
    operand_b = 0x41000000  # +8.0 in IEEE-754 binary32 (4.0 / 8.0 = +0.5 != +2.0)
    expected_result = 0x40000000  # +2.0 in IEEE-754 binary32
    expected_fflags = 0x00  # No exceptions raised
    rm_rne = 0x0  # Round to nearest, ties to even
    max_wait_cycles = 64

    # Drive all inputs to known values and apply asynchronous reset
    dut.rst.value = 1
    dut.start.value = 0
    dut.is_sqrt.value = 1
    dut.a.value = operand_a
    dut.b.value = operand_b
    dut.rm.value = rm_rne
    await Timer(1, unit="ns")

    # Release reset and settle on a rising clock edge in idle state
    dut.rst.value = 0
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    # Initiate a single FSQRT.S operation
    dut.start.value = 1
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    # Deassert start after acceptance while keeping operands and mode constant
    dut.start.value = 0

    busy_val = int(dut.busy.value)
    done_val = int(dut.done.value)
    assert busy_val == 1 and done_val == 0, (
        f"Expected active execution (busy=1, done=0) after start edge, "
        f"got busy={busy_val}, done={done_val}"
    )

    completed = False
    for cycle in range(1, max_wait_cycles + 1):
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")
        busy_val = int(dut.busy.value)
        done_val = int(dut.done.value)

        if done_val == 1:
            assert busy_val == 0, (
                f"Expected busy=0 when done=1 at cycle {cycle}, got busy={busy_val}"
            )
            completed = True
            break

        assert busy_val == 1 and done_val == 0, (
            f"Expected busy=1 and done=0 during active execution at cycle {cycle}, "
            f"got busy={busy_val}, done={done_val}"
        )

    assert completed, (
        f"FSQRT.S operation did not assert done within {max_wait_cycles} cycles"
    )

    observed_result = int(dut.result.value)
    observed_fflags = int(dut.fflags.value)
    assert observed_result == expected_result, (
        f"Expected FSQRT.S result 0x{expected_result:08X} for a=0x{operand_a:08X} "
        f"(b=0x{operand_b:08X}), got 0x{observed_result:08X}"
    )
    assert observed_fflags == expected_fflags, (
        f"Expected fflags 0x{expected_fflags:02X}, got 0x{observed_fflags:02X}"
    )

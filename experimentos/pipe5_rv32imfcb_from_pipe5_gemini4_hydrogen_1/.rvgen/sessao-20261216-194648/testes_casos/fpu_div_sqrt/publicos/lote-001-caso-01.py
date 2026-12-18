import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer


@cocotb.test()
async def test_fpu_div_sqrt_fdiv_normal_handshake(dut):
    """Verify start-to-done multi-cycle handshake for finite normal FDIV.S."""
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    # Drive all inputs before asserting asynchronous reset
    dut.rst.value = 1
    dut.start.value = 0
    dut.is_sqrt.value = 0
    dut.a.value = 0x40800000  # +4.0
    dut.b.value = 0x41000000  # +8.0 (4.0 / 8.0 = 0.5 != sqrt(4.0) = 2.0)
    dut.rm.value = 0x0        # RNE

    await Timer(1, unit="ns")

    rst_result = int(dut.result.value)
    rst_fflags = int(dut.fflags.value)
    rst_busy = int(dut.busy.value)
    rst_done = int(dut.done.value)
    assert rst_result == 0x00000000, (
        f"Expected result 0x00000000 during reset, got 0x{rst_result:08X}"
    )
    assert rst_fflags == 0x00, (
        f"Expected fflags 0x00 during reset, got 0x{rst_fflags:02X}"
    )
    assert rst_busy == 0, f"Expected busy 0 during reset, got {rst_busy}"
    assert rst_done == 0, f"Expected done 0 during reset, got {rst_done}"

    # Release reset and confirm clean idle state on a rising clock edge
    dut.rst.value = 0
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    idle_busy = int(dut.busy.value)
    idle_done = int(dut.done.value)
    assert idle_busy == 0, f"Expected busy 0 in idle state, got {idle_busy}"
    assert idle_done == 0, f"Expected done 0 in idle state, got {idle_done}"

    # Assert start for finite normal FDIV.S: 4.0 / 8.0 = 0.5 (0x3F000000)
    dut.is_sqrt.value = 0
    dut.a.value = 0x40800000
    dut.b.value = 0x41000000
    dut.rm.value = 0x0
    dut.start.value = 1

    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    start_busy = int(dut.busy.value)
    start_done = int(dut.done.value)
    assert start_busy == 1, (
        f"Expected busy 1 after accepting start, got {start_busy}"
    )
    assert start_done == 0, (
        f"Expected done 0 when execution begins, got {start_done}"
    )

    # Deassert start once execution has begun while keeping operands stable
    dut.start.value = 0

    busy_cycles = 1
    completed = False
    max_cycles = 64

    for _ in range(max_cycles):
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")

        cur_done = int(dut.done.value)
        cur_busy = int(dut.busy.value)

        if cur_done == 1:
            assert cur_busy == 0, (
                f"Expected busy 0 when done is 1 at completion, got {cur_busy}"
            )
            obs_result = int(dut.result.value)
            obs_fflags = int(dut.fflags.value)
            assert obs_result == 0x3F000000, (
                f"Expected result 0x3F000000 for 4.0 / 8.0, got 0x{obs_result:08X}"
            )
            assert obs_fflags == 0x00, (
                f"Expected fflags 0x00 at completion, got 0x{obs_fflags:02X}"
            )
            completed = True
            break

        assert cur_busy == 1, (
            f"Expected busy 1 while done is 0 during active execution, got {cur_busy}"
        )
        busy_cycles += 1

    assert completed, (
        f"Expected FDIV.S operation to assert done within {max_cycles} cycles "
        f"(observed {busy_cycles} busy cycles)"
    )

    # Confirm done is asserted for one cycle and lowers on the following cycle
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    post_done = int(dut.done.value)
    post_busy = int(dut.busy.value)
    assert post_done == 0, (
        f"Expected done 0 one cycle after completion pulse, got {post_done}"
    )
    assert post_busy == 0, (
        f"Expected busy 0 one cycle after completion pulse, got {post_busy}"
    )

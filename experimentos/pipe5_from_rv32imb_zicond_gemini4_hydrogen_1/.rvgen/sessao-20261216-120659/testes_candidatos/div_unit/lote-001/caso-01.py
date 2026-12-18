import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer


@cocotb.test()
async def test_div_unit_handshake_timing_divu(dut):
    """Verify cycle-accurate busy/done handshake progression for DIVU from idle."""
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    expected_quotient = 0x00000007

    dut.rst.value = 1
    dut.start.value = 0
    dut.div_op.value = 0x1
    dut.dividend.value = 0x00000027
    dut.divisor.value = 0x00000005
    await Timer(1, unit="ns")
    dut.rst.value = 0

    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    idle_busy = int(dut.busy.value)
    idle_done = int(dut.done.value)
    assert idle_busy == 0, f"Idle state: expected busy=0, got {idle_busy}"
    assert idle_done == 0, f"Idle state: expected done=0, got {idle_done}"

    dut.start.value = 1
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    dut.start.value = 0

    for cycle in range(1, 33):
        busy_val = int(dut.busy.value)
        done_val = int(dut.done.value)
        assert busy_val == 1, (
            f"Execution cycle {cycle}: expected busy=1, got {busy_val}"
        )
        assert done_val == 0, (
            f"Execution cycle {cycle}: expected done=0, got {done_val}"
        )
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")

    comp_busy = int(dut.busy.value)
    comp_done = int(dut.done.value)
    comp_result = int(dut.result.value)
    assert comp_busy == 0, (
        f"Completion cycle: expected busy=0, got {comp_busy}"
    )
    assert comp_done == 1, (
        f"Completion cycle: expected done=1, got {comp_done}"
    )
    assert comp_result == expected_quotient, (
        f"Completion cycle: expected result=0x{expected_quotient:08X}, "
        f"got 0x{comp_result:08X}"
    )

    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    post_busy = int(dut.busy.value)
    post_done = int(dut.done.value)
    post_result = int(dut.result.value)
    assert post_busy == 0, (
        f"Post-completion idle: expected busy=0, got {post_busy}"
    )
    assert post_done == 0, (
        f"Post-completion idle: expected done=0, got {post_done}"
    )
    assert post_result == expected_quotient, (
        f"Post-completion idle: expected retained result=0x{expected_quotient:08X}, "
        f"got 0x{post_result:08X}"
    )

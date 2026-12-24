import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, RisingEdge, Timer


FP_OP_FSUB = 0x1
RM_RNE = 0x0
MAX_LATENCY_EDGES = 16


@cocotb.test()
async def test_fsub_exact_negative_difference(dut):
    """FSUB of 2.0 and 3.0 returns exactly -1.0 with no exception flags."""
    # Drive every non-clock input to a known value while in reset.
    dut.rst.value = 1
    dut.start.value = 0
    dut.kill.value = 0
    dut.fp_op.value = 0x0
    dut.rm.value = RM_RNE
    dut.fs1.value = 0x00000000
    dut.fs2.value = 0x00000000
    dut.fs3.value = 0x00000000

    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    await RisingEdge(dut.clk)

    # Release reset and present the request well away from the rising edge.
    await FallingEdge(dut.clk)
    dut.rst.value = 0
    dut.fp_op.value = FP_OP_FSUB
    dut.rm.value = RM_RNE
    dut.fs1.value = 0x40000000  # +2.0
    dut.fs2.value = 0x40400000  # +3.0
    dut.fs3.value = 0x41200000  # +10.0, unused by FSUB
    dut.start.value = 1

    # Support: the first rising edge out of reset accepts the request.
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    busy = int(dut.busy.value)
    assert busy == 1, (
        f"FSUB acceptance: expected busy=1 after the accepting edge, "
        f"observed busy={busy}"
    )
    dut.start.value = 0

    # Support: wait for completion within the contractual latency bound.
    completed = False
    for _ in range(MAX_LATENCY_EDGES):
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")
        if int(dut.done.value) == 1:
            completed = True
            break

    assert completed, (
        f"FSUB completion: expected done=1 within {MAX_LATENCY_EDGES} rising "
        f"edges after the accepting edge, observed done=0 throughout"
    )

    # Focal: exact negative difference and no flags, sampled while done=1.
    expected_result = 0xBF800000  # -1.0
    expected_flags = 0x00
    observed_result = int(dut.result.value)
    observed_flags = int(dut.flags.value)

    assert observed_result == expected_result, (
        f"FSUB 0x40000000 - 0x40400000 (RNE): "
        f"expected result=0x{expected_result:08X}, "
        f"observed result=0x{observed_result:08X}"
    )
    assert observed_flags == expected_flags, (
        f"FSUB 0x40000000 - 0x40400000 (RNE): "
        f"expected flags=0x{expected_flags:02X}, "
        f"observed flags=0x{observed_flags:02X}"
    )

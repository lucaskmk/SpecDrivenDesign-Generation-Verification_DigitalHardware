import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, RisingEdge, Timer


FP_OP_FMADD = 0x3
RM_RNE = 0x0
MAX_LATENCY_EDGES = 16


@cocotb.test()
async def test_fmadd_exact_positive_normals(dut):
    """FMADD of 2.0 * 3.0 + 10.0 returns exactly 16.0 with no flags."""
    fs1 = 0x40000000  # 2.0
    fs2 = 0x40400000  # 3.0
    fs3 = 0x41200000  # 10.0
    expected_result = 0x41800000  # 16.0
    expected_flags = 0x00

    # Drive every input to a known value while reset is asserted.
    dut.rst.value = 1
    dut.start.value = 0
    dut.kill.value = 0
    dut.fp_op.value = 0x0
    dut.rm.value = RM_RNE
    dut.fs1.value = 0x00000000
    dut.fs2.value = 0x00000000
    dut.fs3.value = 0x00000000

    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    # Hold reset across one rising edge, then release it away from the edge.
    await RisingEdge(dut.clk)
    await FallingEdge(dut.clk)
    dut.rst.value = 0

    # Present a single FMADD request, stable before the accepting edge.
    dut.fp_op.value = FP_OP_FMADD
    dut.rm.value = RM_RNE
    dut.fs1.value = fs1
    dut.fs2.value = fs2
    dut.fs3.value = fs3
    dut.start.value = 1

    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    # Support: the request was accepted.
    observed_busy = int(dut.busy.value)
    assert observed_busy == 1, (
        "FMADD acceptance: expected busy=1 after the accepting edge, "
        f"observed busy={observed_busy}"
    )
    dut.start.value = 0

    # Support: completion within the contractual bound. The accepting edge
    # is not counted, and no specific latency is required.
    completed = False
    for _ in range(MAX_LATENCY_EDGES):
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")
        if int(dut.done.value) == 1:
            completed = True
            break

    assert completed, (
        f"FMADD completion: expected done=1 within {MAX_LATENCY_EDGES} rising "
        "edges after the accepting edge, observed done=0 throughout"
    )

    # Focal: exact fused value and flags, sampled in the done cycle.
    observed_result = int(dut.result.value)
    observed_flags = int(dut.flags.value)

    assert observed_result == expected_result, (
        f"FMADD fs1=0x{fs1:08X} fs2=0x{fs2:08X} fs3=0x{fs3:08X} RNE: "
        f"expected result=0x{expected_result:08X}, "
        f"observed result=0x{observed_result:08X}"
    )
    assert observed_flags == expected_flags, (
        f"FMADD fs1=0x{fs1:08X} fs2=0x{fs2:08X} fs3=0x{fs3:08X} RNE: "
        f"expected flags=0x{expected_flags:02X}, "
        f"observed flags=0x{observed_flags:02X}"
    )
